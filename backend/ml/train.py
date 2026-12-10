"""Train the earnings-outlook model and write artifacts the API serves.

    cd backend && python -m ml.train

Task: given a company's fundamentals as of fiscal year t, predict whether its
net profit in FY t+1 will be higher than in FY t.

Evaluation is walk-forward (expanding window): for each test year Y we train
only on rows from years < Y, so every score is out-of-time, the way the model
would actually have been used.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import FEATURE_LABELS, FEATURES, PL, RT, SALES, build_features, label
from .parsing import Company, load_all

BACKEND = Path(__file__).resolve().parent.parent
REPORTS = BACKEND / "app" / "scraper" / "stock_reports"
TICKER_MAP = BACKEND / "app" / "scraper" / "data" / "ticker_info_map.json"
ARTIFACTS = BACKEND / "artifacts"

MIN_YEAR = 2014           # earlier years have too few companies to be representative
TEST_YEARS = range(2019, 2025)
BULLISH, BEARISH = 0.70, 0.50   # probability cut-offs for the signal shown in the app
SEED = 42


def gbm() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40,
        l2_regularization=1.0, early_stopping=True, validation_fraction=0.15,
        n_iter_no_change=20, random_state=SEED,
    )


def logreg():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                         LogisticRegression(max_iter=2000, C=0.5))


def build_dataset(companies: list[Company]) -> pd.DataFrame:
    rows = []
    for c in companies:
        for t in c.fiscal_years:
            f = build_features(c, t)
            if f is not None:
                rows.append({**f, "symbol": c.symbol, "year": t, "y": label(c, t)})
    return pd.DataFrame(rows)


def signal(p: float) -> str:
    return "bullish" if p >= BULLISH else "bearish" if p < BEARISH else "neutral"


def scores(y: np.ndarray, p: np.ndarray) -> dict:
    return {
        "auc": round(float(roc_auc_score(y, p)), 4),
        "accuracy": round(float(accuracy_score(y, p >= 0.5)), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
    }


def walk_forward(data: pd.DataFrame) -> dict:
    """Expanding-window backtest of the GBM against simpler baselines."""
    per_year, pooled = [], {k: ([], []) for k in ("gbm", "logreg", "momentum", "base_rate")}
    for year in TEST_YEARS:
        train, test = data[data.year < year], data[data.year == year]
        X_tr, y_tr, X_te, y_te = train[FEATURES], train.y.values, test[FEATURES], test.y.values

        preds = {
            "gbm": gbm().fit(X_tr, y_tr).predict_proba(X_te)[:, 1],
            "logreg": logreg().fit(X_tr, y_tr).predict_proba(X_te)[:, 1],
            # Naive rule: "growth continues" — grew last year => grows next year.
            "momentum": (test.profit_growth_1y.fillna(0) > 0).astype(float).values * 0.5 + 0.25,
            "base_rate": np.full(len(test), y_tr.mean()),
        }
        row = {"test_year": f"FY{year} → FY{year + 1}", "n_train": len(train), "n_test": len(test),
               "positive_rate": round(float(y_te.mean()), 4)}
        for name, p in preds.items():
            row[name] = scores(y_te, p)
            pooled[name][0].append(y_te)
            pooled[name][1].append(p)
        per_year.append(row)
        print(f"  {row['test_year']}: GBM AUC {row['gbm']['auc']:.3f} | "
              f"LogReg {row['logreg']['auc']:.3f} | momentum {row['momentum']['auc']:.3f}")

    overall = {name: scores(np.concatenate(ys), np.concatenate(ps)) for name, (ys, ps) in pooled.items()}

    # How useful is each signal bucket? (precision of the label the app shows)
    y_all, p_all = np.concatenate(pooled["gbm"][0]), np.concatenate(pooled["gbm"][1])
    buckets = {}
    for name in ("bullish", "neutral", "bearish"):
        mask = np.array([signal(p) == name for p in p_all])
        buckets[name] = {"share_of_stocks": round(float(mask.mean()), 4),
                         "actual_growth_rate": round(float(y_all[mask].mean()), 4) if mask.any() else None}

    # Calibration: predicted probability vs observed frequency, in deciles.
    bins = pd.qcut(p_all, 10, labels=False, duplicates="drop")
    calibration = [{"predicted": round(float(p_all[bins == b].mean()), 3),
                    "observed": round(float(y_all[bins == b].mean()), 3),
                    "n": int((bins == b).sum())} for b in np.unique(bins)]

    # Pooled AUC is dragged down by year-to-year base-rate swings (e.g. the FY21
    # post-COVID rebound), so the per-year mean is the fairer headline number.
    mean_auc = {name: round(float(np.mean([r[name]["auc"] for r in per_year])), 4) for name in pooled}

    return {"per_year": per_year, "overall": overall, "mean_auc_by_year": mean_auc,
            "signal_buckets": buckets,
            "calibration": calibration, "base_rate": round(float(y_all.mean()), 4)}


def explain(model, X: pd.DataFrame, medians: pd.Series, top_k: int = 3) -> list[dict]:
    """Per-stock attribution: how much does the probability move if one feature is
    reset to the training median? Positive = pushes towards growth."""
    base = model.predict_proba(X)[:, 1]
    deltas = np.zeros((len(X), len(FEATURES)))
    for j, f in enumerate(FEATURES):
        X_ref = X.copy()
        X_ref[f] = medians[f]
        deltas[:, j] = base - model.predict_proba(X_ref)[:, 1]

    out = []
    for i in range(len(X)):
        order = np.argsort(-np.abs(deltas[i]))
        drivers = []
        for j in order:
            v = X.iloc[i, j]
            if np.isnan(v) or abs(deltas[i, j]) < 0.005:
                continue
            drivers.append({"feature": FEATURES[j], "label": FEATURE_LABELS[FEATURES[j]],
                            "value": round(float(v), 4), "impact": round(float(deltas[i, j]), 4)})
            if len(drivers) == top_k * 2:
                break
        out.append(drivers)
    return out


def snapshot(c: Company, years: list[int]) -> dict:
    """Small history the app can chart, in ₹ crore."""
    def series(sec, *metrics):
        return [None if np.isnan(v := c.a(sec, *metrics, year=y)) else v for y in years]
    return {
        "years": years,
        "sales": series(PL, *SALES),
        "net_profit": series(PL, "Net Profit"),
        "opm": series(PL, "OPM %", "Financing Margin %"),
        "roce": series(RT, "ROCE %"),
    }


def main() -> None:
    t0 = time.time()
    ARTIFACTS.mkdir(exist_ok=True)
    print("Loading reports…")
    companies = load_all(REPORTS)
    data = build_dataset(companies)
    labelled = data[data.y.notna() & (data.year >= MIN_YEAR)].reset_index(drop=True)
    print(f"  {len(companies)} companies, {len(labelled)} labelled company-years")

    print("Walk-forward backtest…")
    backtest = walk_forward(labelled)

    print("Fitting final model on all labelled years…")
    model = gbm().fit(labelled[FEATURES], labelled.y.values)
    holdout = labelled[labelled.year == max(TEST_YEARS)]
    imp = permutation_importance(gbm().fit(labelled[labelled.year < max(TEST_YEARS)][FEATURES],
                                           labelled[labelled.year < max(TEST_YEARS)].y.values),
                                 holdout[FEATURES], holdout.y.values, scoring="roc_auc",
                                 n_repeats=5, random_state=SEED)
    importance = sorted(
        ({"feature": f, "label": FEATURE_LABELS[f], "importance": round(float(m), 4)}
         for f, m in zip(FEATURES, imp.importances_mean)),
        key=lambda d: -d["importance"])

    # Live predictions: each company's most recent fiscal year.
    latest = data.sort_values("year").groupby("symbol").tail(1).reset_index(drop=True)
    latest = latest[latest.year >= max(TEST_YEARS)].reset_index(drop=True)  # skip stale filers
    proba = model.predict_proba(latest[FEATURES])[:, 1]
    drivers = explain(model, latest[FEATURES], labelled[FEATURES].median())

    names = json.loads(TICKER_MAP.read_text()) if TICKER_MAP.exists() else {}
    by_symbol = {c.symbol: c for c in companies}
    predictions = []
    for i, row in latest.iterrows():
        c = by_symbol[row.symbol]
        hist = [y for y in c.fiscal_years if y <= row.year][-6:]
        predictions.append({
            "symbol": row.symbol,
            "name": names.get(row.symbol, {}).get("name_of_company", row.symbol),
            "as_of": f"FY{row.year}",
            "target": f"FY{row.year + 1}",
            "probability": round(float(proba[i]), 4),
            "signal": signal(proba[i]),
            "drivers": drivers[i],
            "metrics": {f: (None if np.isnan(row[f]) else round(float(row[f]), 4)) for f in FEATURES},
            "history": snapshot(c, hist),
        })
    predictions.sort(key=lambda p: -p["probability"])

    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "task": "Will net profit in the next fiscal year exceed this year's?",
        "model": "HistGradientBoostingClassifier",
        "n_companies": len(companies),
        "n_training_rows": len(labelled),
        "n_features": len(FEATURES),
        "train_years": f"FY{int(labelled.year.min())}–FY{int(labelled.year.max())}",
        "thresholds": {"bullish": BULLISH, "bearish": BEARISH},
        "backtest": backtest,
        "feature_importance": importance,
        "signal_counts": pd.Series([p["signal"] for p in predictions]).value_counts().to_dict(),
    }

    joblib.dump({"model": model, "features": FEATURES}, ARTIFACTS / "model.joblib")
    (ARTIFACTS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (ARTIFACTS / "predictions.json").write_text(json.dumps(predictions))

    o = backtest["overall"]
    print("Mean per-year AUC:", backtest["mean_auc_by_year"])
    print(f"\nPooled out-of-time AUC — GBM {o['gbm']['auc']:.3f} | LogReg {o['logreg']['auc']:.3f} | "
          f"momentum {o['momentum']['auc']:.3f} | base rate {o['base_rate']['auc']:.3f}")
    print("Signal buckets:", json.dumps(backtest["signal_buckets"]))
    print("Top features:", ", ".join(d["label"] for d in importance[:6]))
    print(f"Wrote {len(predictions)} predictions to {ARTIFACTS} in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
