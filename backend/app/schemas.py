from typing import Literal

from pydantic import BaseModel

Signal = Literal["bullish", "neutral", "bearish"]


class Driver(BaseModel):
    feature: str
    label: str
    value: float
    impact: float  # change in probability attributable to this feature


class History(BaseModel):
    years: list[int]
    sales: list[float | None]
    net_profit: list[float | None]
    opm: list[float | None]
    roce: list[float | None]


class StockSummary(BaseModel):
    symbol: str
    name: str
    as_of: str
    target: str
    probability: float
    signal: Signal
    sales_growth_1y: float | None = None
    profit_growth_1y: float | None = None


class StockList(BaseModel):
    total: int
    items: list[StockSummary]


class StockDetail(BaseModel):
    symbol: str
    name: str
    as_of: str
    target: str
    probability: float
    signal: Signal
    drivers: list[Driver]
    metrics: dict[str, float | None]
    history: History


class ModelCard(BaseModel):
    trained_at: str
    task: str
    model: str
    n_companies: int
    n_training_rows: int
    n_features: int
    train_years: str
    thresholds: dict[str, float]
    backtest: dict
    feature_importance: list[dict]
    signal_counts: dict[str, int]
