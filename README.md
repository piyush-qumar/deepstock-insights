# DeepStock Insights

An end-to-end ML product for Indian equities. It **scrapes the financials of 2,100+ NSE-listed companies, engineers point-in-time features, trains a gradient-boosted model to predict whether a company's net profit will grow next year, and serves explained predictions to a React Native app** through a FastAPI backend.

```
 NSE equity list ──► Screener.in scraper ──► 2,108 per-company CSVs ──► (optional) MongoDB
                                                   │
                                                   ▼
                                  ml/parsing.py   multi-table CSV → time series
                                  ml/features.py  33 point-in-time features
                                  ml/train.py     walk-forward backtest → model + artifacts
                                                   │
                                                   ▼
                                 FastAPI  /stocks  /stocks/{symbol}  /model
                                                   │
                                                   ▼
                       React Native app: ranked list · per-stock explanation · model card
```

## The prediction task

> Given everything published up to fiscal year **t**, will the company's net profit in **t+1** beat **t**?

The scraped pages hold fundamentals but no daily prices, so the model targets **earnings direction**, a main long-run driver of stock returns that can be backtested with no look-ahead. The app turns the probability into a signal: **bullish** (≥ 70%), **bearish** (< 50%) or **neutral**.

## Results (walk-forward, out-of-time)

For each test year the model is retrained only on earlier years, the way it would really have been used.

| Test window | Companies | Grew (base rate) | **Gradient boosting** | Logistic regression | "Growth continues" rule |
|---|---|---|---|---|---|
| FY19 → FY20 | 1,300 | 45% | **0.585** | 0.598 | 0.476 |
| FY20 → FY21 | 1,388 | 61% | **0.603** | 0.597 | 0.495 |
| FY21 → FY22 | 1,456 | 73% | **0.602** | 0.595 | 0.454 |
| FY22 → FY23 | 1,497 | 58% | **0.611** | 0.594 | 0.495 |
| FY23 → FY24 | 1,537 | 65% | **0.651** | 0.560 | 0.527 |
| FY24 → FY25 | 1,536 | 62% | **0.651** | 0.576 | 0.526 |
| **Mean AUC** | | | **0.617** | 0.587 | 0.495 |

**Do the signals mean anything?** Across all backtest years:

| Signal | Share of stocks | Actually grew profit next year |
|---|---|---|
| Bullish | 20% | **72.6%** |
| Neutral | 54% | 62.0% |
| Bearish | 26% | **49.9%** |

That is a **23-point spread** between bullish and bearish picks, against a 61% base rate.

## Findings worth discussing

- **Naive momentum fails.** "It grew last year, so it will grow again" scores an AUC of about 0.50, no better than chance. Earnings swing back toward their average: a bad year is often followed by recovery, and a spike by a fall. The model learns this from features such as *profit vs 3-year average*.
- **Earnings quality matters.** The most important feature is *other income / pre-tax profit*. Profit propped up by one-off or non-operating income tends not to repeat. Tax rate and net margin rank high for the same reason.
- **Fresh quarterly data helps the most.** *Q4 YoY sales and profit growth* rank #2 and #3. Quarterly history only exists for recent years, which is why AUC jumps from about 0.60 to 0.65 in FY24 and FY25. More quarterly history is the clearest way to improve the model.
- **Gradient boosting beats the linear model** by a widening margin in recent years. The relationships are non-linear: margins, leverage and loss-making status interact.

## Engineering decisions

| Decision | Why |
|---|---|
| **Point-in-time features** (`build_features(company, t)` reads only data ≤ year t) | Prevents look-ahead leakage; a unit test changes year t+1's numbers and asserts the features don't change. |
| **Walk-forward backtest instead of a random split** | A random split leaks future years into training and inflates scores. |
| **Mean per-year AUC as the headline**, not pooled AUC | Base rates swing from 45% to 73% (COVID crash, then rebound), which distorts a pooled AUC (0.605). |
| **Compared against baselines** | The model has to beat a base rate, a naive rule and a linear model to justify itself. |
| **Growth measured against `abs(previous)`** | Going from a loss of ₹100 Cr to a loss of ₹50 Cr counts as improvement, not a "−50%" decline. |
| **Aliases for metrics** (`Sales`/`Revenue`, `Operating Profit`/`Financing Profit`) | Banks and NBFCs report in a different format; 83 such companies stay in the dataset. |
| **Per-stock explanations** | For each prediction, each feature is reset to the training median and the probability is recomputed. This is a simple, model-agnostic attribution (the same idea as SHAP, at a fraction of the cost) that powers the app's "Why the model thinks so" section. |
| **Predictions precomputed in batch and served from memory** | Fundamentals change quarterly, so live inference adds nothing. The API needs no database and responds in milliseconds. |
| **MongoDB optional** | Raw reports can still be loaded with `python -m app.async_main` and served under `/raw/*`. |

## Known limitations (and next steps)

- **The target is profit direction, not stock returns.** Adding daily price data would allow a forward-return target and a long/short backtest.
- **Loss-making companies rank high.** A loss is an easy base to beat, which is correct but not always investable. A magnitude target (for example, growth above 10%) or excluding loss-makers would fix this.
- **Calibration is off at the low end.** When the model predicts 30%, about 41% of those companies actually grew. Isotonic calibration on a held-out year is a cheap fix.
- **Only March fiscal years are used.** Companies with other year-ends are not used for training.
- **The scraper runs sequentially** with polite delays. Running it with asyncio and a rate limiter would speed up refreshes.

## Running it

**Backend**

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
python -m ml.train                        # ~10 s: backtest, train, write artifacts/
python -m uvicorn app.main:app --reload   # http://localhost:8000/docs
pytest -q
```

**Refreshing the data** (slow, about 1 hour for every listed company):

```bash
cd backend/app/scraper && python get_nse_codes.py && python screener_scraper.py
```

**App**

```bash
cd frontend
npm install
npm run ios        # or: npm run android
npm test
```

The app calls `localhost:8000` (or `10.0.2.2:8000` on the Android emulator). To use a physical device, change `API_URL` in `frontend/src/api/client.ts`.

## API

| Endpoint | Description |
|---|---|
| `GET /stocks?q=&signal=&sort=&limit=&offset=` | Search, filter and paginate predictions |
| `GET /stocks/{symbol}` | Prediction, top drivers, key metrics and 6-year history |
| `GET /model` | Backtest by year, signal hit-rates, calibration and feature importance |
| `GET /health` | Liveness and model version |

## Stack

Python · pandas · scikit-learn (HistGradientBoosting) · FastAPI · Pydantic · MongoDB (Motor) · BeautifulSoup · React Native 0.78 · TypeScript · React Navigation · Jest · pytest

---

*A statistical estimate from historical fundamentals; not investment advice.*
