"""Point-in-time feature engineering.

`build_features(company, t)` only reads data dated at or before the fiscal year
ending March `t`, so a row built for year t can be paired with the outcome in
year t+1 without leaking the future into training.
"""
from __future__ import annotations

import numpy as np

from .parsing import Company

PL, BS, CF, RT, SH = "Profit & Loss", "Balance Sheet", "Cash Flows", "Ratios", "Shareholding Pattern (Yearly)"
QR = "Quarterly Results"

SALES = ("Sales", "Revenue")
OP = ("Operating Profit", "Financing Profit")

# Human-readable names, used by the API and the app to explain predictions.
FEATURE_LABELS = {
    "sales_growth_1y": "Sales growth (1y)",
    "sales_cagr_3y": "Sales CAGR (3y)",
    "profit_growth_1y": "Net profit growth (1y)",
    "profit_growth_prev": "Net profit growth (prior year)",
    "profit_vs_3y_avg": "Net profit vs 3y average",
    "growth_streak_3y": "Profit growth streak (of last 3y)",
    "loss_making": "Loss-making this year",
    "opm": "Operating margin %",
    "opm_change": "Operating margin change (pp)",
    "net_margin": "Net margin %",
    "roce": "ROCE %",
    "roce_change": "ROCE change (pp)",
    "roe": "Return on equity",
    "debt_to_equity": "Debt / equity",
    "interest_coverage": "Interest coverage (x)",
    "cfo_to_profit": "Operating cash flow / net profit",
    "cfo_margin": "Operating cash flow / sales",
    "capex_intensity": "Investing outflow / sales",
    "asset_growth": "Total asset growth (1y)",
    "other_income_share": "Other income / pre-tax profit",
    "tax_rate": "Tax rate %",
    "dividend_payout": "Dividend payout %",
    "working_capital_days": "Working capital days",
    "ccc_change": "Cash conversion cycle change (days)",
    "promoter_pct": "Promoter holding %",
    "promoter_change": "Promoter holding change (pp)",
    "fii_change": "FII holding change (pp)",
    "dii_change": "DII holding change (pp)",
    "shareholder_growth": "Shareholder count growth",
    "log_sales": "Company size (log sales)",
    "q4_sales_yoy": "Q4 sales growth YoY",
    "q4_profit_yoy": "Q4 net profit growth YoY",
    "is_financial": "Bank / NBFC reporting format",
}
FEATURES = list(FEATURE_LABELS)


def _div(a: float, b: float, clip: float = 10.0) -> float:
    if np.isnan(a) or np.isnan(b) or b == 0:
        return np.nan
    return float(np.clip(a / b, -clip, clip))


def _growth(cur: float, prev: float) -> float:
    """Growth that stays meaningful when the base is negative (loss -> smaller loss is growth)."""
    if np.isnan(cur) or np.isnan(prev) or prev == 0:
        return np.nan
    return float(np.clip((cur - prev) / abs(prev), -10, 10))


def _diff(a: float, b: float) -> float:
    return np.nan if np.isnan(a) or np.isnan(b) else a - b


def build_features(c: Company, t: int) -> dict[str, float] | None:
    np_t = c.a(PL, "Net Profit", year=t)
    sales_t = c.a(PL, *SALES, year=t)
    if np.isnan(np_t) or np.isnan(sales_t):
        return None

    np_1, np_2, np_3 = (c.a(PL, "Net Profit", year=t - k) for k in (1, 2, 3))
    sales_1, sales_3 = c.a(PL, *SALES, year=t - 1), c.a(PL, *SALES, year=t - 3)
    opm_t, opm_1 = c.a(PL, "OPM %", "Financing Margin %", year=t), c.a(PL, "OPM %", "Financing Margin %", year=t - 1)
    roce_t, roce_1 = c.a(RT, "ROCE %", year=t), c.a(RT, "ROCE %", year=t - 1)
    equity = c.a(BS, "Equity Capital", year=t) + c.a(BS, "Reserves", year=t)
    borrowings = c.a(BS, "Borrowings", "Borrowing", year=t)
    interest = c.a(PL, "Interest", year=t)
    op_t = c.a(PL, *OP, year=t)
    cfo = c.a(CF, "Cash from Operating Activity", year=t)
    cfi = c.a(CF, "Cash from Investing Activity", year=t)
    pbt = c.a(PL, "Profit before tax", year=t)

    history = [np_1, np_2, np_3]
    streak_pairs = [(np_t, np_1), (np_1, np_2), (np_2, np_3)]
    streak = [cur > prev for cur, prev in streak_pairs if not (np.isnan(cur) or np.isnan(prev))]
    avg3 = np.nanmean(history) if not all(np.isnan(history)) else np.nan

    q_now, q_prev = (t, 3), (t - 1, 3)

    return {
        "sales_growth_1y": _growth(sales_t, sales_1),
        "sales_cagr_3y": (float(np.clip((sales_t / sales_3) ** (1 / 3) - 1, -1, 5))
                          if sales_3 and sales_3 > 0 and sales_t > 0 else np.nan),
        "profit_growth_1y": _growth(np_t, np_1),
        "profit_growth_prev": _growth(np_1, np_2),
        "profit_vs_3y_avg": _growth(np_t, avg3),
        "growth_streak_3y": float(sum(streak)) if streak else np.nan,
        "loss_making": float(np_t < 0),
        "opm": opm_t,
        "opm_change": _diff(opm_t, opm_1),
        "net_margin": _div(np_t * 100, sales_t, clip=500),
        "roce": roce_t,
        "roce_change": _diff(roce_t, roce_1),
        "roe": _div(np_t, equity) if equity > 0 else np.nan,
        "debt_to_equity": _div(borrowings, equity, clip=50) if equity > 0 else np.nan,
        "interest_coverage": _div(op_t, interest, clip=100),
        "cfo_to_profit": _div(cfo, abs(np_t)),
        "cfo_margin": _div(cfo, sales_t),
        "capex_intensity": _div(-cfi, sales_t),
        "asset_growth": _growth(c.a(BS, "Total Assets", year=t), c.a(BS, "Total Assets", year=t - 1)),
        "other_income_share": _div(c.a(PL, "Other Income", year=t), abs(pbt)),
        "tax_rate": float(np.clip(c.a(PL, "Tax %", year=t), -100, 100)),
        "dividend_payout": float(np.clip(c.a(PL, "Dividend Payout %", year=t), -200, 200)),
        "working_capital_days": c.a(RT, "Working Capital Days", year=t),
        "ccc_change": _diff(c.a(RT, "Cash Conversion Cycle", year=t), c.a(RT, "Cash Conversion Cycle", year=t - 1)),
        "promoter_pct": c.a(SH, "Promoters", year=t),
        "promoter_change": _diff(c.a(SH, "Promoters", year=t), c.a(SH, "Promoters", year=t - 1)),
        "fii_change": _diff(c.a(SH, "FIIs", year=t), c.a(SH, "FIIs", year=t - 1)),
        "dii_change": _diff(c.a(SH, "DIIs", year=t), c.a(SH, "DIIs", year=t - 1)),
        "shareholder_growth": _growth(c.a(SH, "No. of Shareholders", year=t),
                                      c.a(SH, "No. of Shareholders", year=t - 1)),
        "log_sales": float(np.log1p(max(sales_t, 0))),
        "q4_sales_yoy": _growth(c.q(QR, *SALES, period=q_now), c.q(QR, *SALES, period=q_prev)),
        "q4_profit_yoy": _growth(c.q(QR, "Net Profit", period=q_now), c.q(QR, "Net Profit", period=q_prev)),
        "is_financial": float("Revenue" in c.annual.get(PL, {})),
    }


def label(c: Company, t: int) -> float:
    """1 if net profit in FY t+1 beats FY t, 0 if not, nan if unknown."""
    cur, nxt = c.a(PL, "Net Profit", year=t), c.a(PL, "Net Profit", year=t + 1)
    if np.isnan(cur) or np.isnan(nxt):
        return np.nan
    return float(nxt > cur)
