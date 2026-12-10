import os

import pandas as pd
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()

# .env historically used MONGODB_URI; accept both names.
MONGO_URI = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI") or "mongodb://localhost:27017"
DATABASE_NAME = os.getenv("DATABASE_NAME", "deepstock")

client = AsyncIOMotorClient(MONGO_URI)
db = client[DATABASE_NAME]


async def insert_equity_list_async(csv_path: str):
    print(f"📁 Reading CSV from: {csv_path}")
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()
    df = df.dropna(subset=["SYMBOL"])
    df["SYMBOL"] = df["SYMBOL"].str.strip()

    records = df[["SYMBOL", "NAME OF COMPANY", "DATE OF LISTING", "ISIN NUMBER"]].rename(
        columns={
            "SYMBOL": "symbol",
            "NAME OF COMPANY": "company_name",
            "DATE OF LISTING": "date_of_listing",
            "ISIN NUMBER": "isin",
        }
    ).to_dict(orient="records")

    await db.equity_list.delete_many({})
    await db.equity_list.insert_many(records)
    await db.equity_list.create_index("symbol", unique=True)
    print("✅ Equity list inserted successfully.")


async def insert_stock_reports_async(csv_folder_path: str):
    await db.stock_reports.delete_many({})

    docs = []
    for filename in os.listdir(csv_folder_path):
        if not filename.endswith(".csv"):
            continue
        symbol = filename.rsplit(".", 1)[0]
        df = pd.read_csv(os.path.join(csv_folder_path, filename))
        df.columns = [col if not col.startswith("Unnamed") else "Metrics" for col in df.columns]
        df.columns = df.columns.str.strip()
        df = df[df["Section"].notna() & (df["Section"].str.strip() != "")]
        df = df.astype(object).where(df.notna(), None)  # NaN is not valid BSON-friendly JSON

        stock_data = {"symbol": symbol, "sections": {}}
        for section_name in df["Section"].unique():
            section_df = df[df["Section"] == section_name].drop(columns=["Section"])
            stock_data["sections"][section_name] = section_df.to_dict(orient="records")
        docs.append(stock_data)

        if len(docs) == 200:  # batch writes instead of one round-trip per stock
            await db.stock_reports.insert_many(docs)
            docs = []
    if docs:
        await db.stock_reports.insert_many(docs)
    await db.stock_reports.create_index("symbol", unique=True)
    print("✅ Stock reports inserted as one document per stock.")
