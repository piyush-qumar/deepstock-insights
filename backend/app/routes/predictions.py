from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.schemas import ModelCard, StockDetail, StockList, StockSummary
from app.store import store

router = APIRouter(tags=["Predictions"])

SUMMARY_FIELDS = StockSummary.model_fields.keys()


def _summary(p: dict) -> dict:
    return {k: p[k] for k in SUMMARY_FIELDS if k in p} | {
        "sales_growth_1y": p["metrics"].get("sales_growth_1y"),
        "profit_growth_1y": p["metrics"].get("profit_growth_1y"),
    }


@router.get("/stocks", response_model=StockList)
def list_stocks(
    q: str | None = Query(None, description="Search by symbol or company name"),
    signal: Literal["bullish", "neutral", "bearish"] | None = None,
    sort: Literal["probability", "-probability", "symbol"] = "-probability",
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    items = store.predictions
    if q:
        needle = q.strip().lower()
        items = [p for p in items if needle in p["symbol"].lower() or needle in p["name"].lower()]
    if signal:
        items = [p for p in items if p["signal"] == signal]
    key, reverse = sort.lstrip("-"), sort.startswith("-")
    items = sorted(items, key=lambda p: p[key], reverse=reverse)
    return {"total": len(items), "items": [_summary(p) for p in items[offset: offset + limit]]}


@router.get("/stocks/{symbol}", response_model=StockDetail)
def get_stock(symbol: str):
    p = store.by_symbol.get(symbol.upper())
    if p is None:
        raise HTTPException(404, f"No prediction for {symbol}")
    return p


@router.get("/model", response_model=ModelCard)
def model_card():
    """Backtest results, calibration and feature importance — the 'why trust this' page."""
    if not store.metrics:
        raise HTTPException(503, "Model metrics not available")
    return store.metrics
