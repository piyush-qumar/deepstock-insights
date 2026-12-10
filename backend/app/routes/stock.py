"""Raw data endpoints backed by MongoDB (optional; needs `motor` and a running DB)."""
from fastapi import APIRouter, HTTPException

from app.db import db

router = APIRouter(prefix="/raw", tags=["Raw data (MongoDB)"])

NO_ID = {"_id": 0}  # ObjectId is not JSON-serialisable


@router.get("/reports/{symbol}")
async def get_report(symbol: str):
    doc = await db.stock_reports.find_one({"symbol": symbol.upper()}, NO_ID)
    if doc is None:
        raise HTTPException(404, f"No report for {symbol}")
    return doc


@router.get("/equities/{symbol}")
async def get_equity(symbol: str):
    doc = await db.equity_list.find_one({"symbol": symbol.upper()}, NO_ID)
    if doc is None:
        raise HTTPException(404, f"Unknown symbol {symbol}")
    return doc
