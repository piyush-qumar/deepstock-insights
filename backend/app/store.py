"""In-memory store for model artifacts produced by `python -m ml.train`.

Predictions are recomputed offline (fundamentals only change quarterly), so the
API just serves a precomputed snapshot — fast, cheap, and no DB required.
"""
from __future__ import annotations

import json
from pathlib import Path

ARTIFACTS = Path(__file__).resolve().parent.parent / "artifacts"


class PredictionStore:
    def __init__(self, artifacts: Path = ARTIFACTS):
        self.artifacts = artifacts
        self.predictions: list[dict] = []
        self.by_symbol: dict[str, dict] = {}
        self.metrics: dict = {}

    def load(self) -> "PredictionStore":
        pred_path, metrics_path = self.artifacts / "predictions.json", self.artifacts / "metrics.json"
        if not pred_path.exists():
            raise FileNotFoundError(
                f"{pred_path} not found — run `python -m ml.train` from the backend folder first.")
        self.predictions = json.loads(pred_path.read_text())
        self.by_symbol = {p["symbol"]: p for p in self.predictions}
        self.metrics = json.loads(metrics_path.read_text()) if metrics_path.exists() else {}
        return self


store = PredictionStore()
