"""Load the scraped NSE equity list and Screener reports into MongoDB.

    cd backend && python -m app.async_main
"""
import asyncio
from pathlib import Path

from app.db import insert_equity_list_async, insert_stock_reports_async

SCRAPER = Path(__file__).resolve().parent / "scraper"


async def main():
    await insert_equity_list_async(str(SCRAPER / "data" / "nse_equity_list.csv"))
    await insert_stock_reports_async(str(SCRAPER / "stock_reports"))


if __name__ == "__main__":
    asyncio.run(main())
