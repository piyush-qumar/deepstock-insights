from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import predictions
from app.store import store

log = logging.getLogger("deepstock")


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.load()
    log.info("Loaded %d predictions", len(store.predictions))
    yield


app = FastAPI(
    title="DeepStock Insights API",
    description="Earnings-outlook predictions for NSE-listed companies, built from scraped fundamentals.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])
app.include_router(predictions.router)

# Raw MongoDB endpoints are optional: the app works from model artifacts alone.
try:
    from app.routes import stock
    app.include_router(stock.router)
except ImportError as exc:  # motor not installed
    log.warning("MongoDB routes disabled: %s", exc)


@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok", "predictions": len(store.predictions),
            "model_trained_at": store.metrics.get("trained_at")}
