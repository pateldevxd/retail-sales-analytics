"""
Step 2a - Load the cleaned tables into a SQL database.

Default: a local SQLite file at data/olist.db (no install needed).
PostgreSQL / MySQL: set DATABASE_URL first, for example
    set DATABASE_URL=postgresql://user:password@localhost:5432/olist   (Windows)
    pip install sqlalchemy psycopg2-binary

Run from the project folder:  python src/load_to_db.py
"""
import os
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data/clean"
TABLES = ["customers", "sellers", "products", "orders", "order_items", "payments", "reviews"]
DATE_COLS = {
    "orders": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
               "order_delivered_customer_date", "order_estimated_delivery_date"],
    "order_items": ["shipping_limit_date"],
    "reviews": ["review_creation_date", "review_answer_timestamp"],
}


def connect():
    url = os.getenv("DATABASE_URL")
    if url:
        from sqlalchemy import create_engine  # only needed for PostgreSQL / MySQL
        return create_engine(url), url.split(":")[0]
    db = Path(os.getenv("OLIST_DB", ROOT / "data/olist.db"))
    db.unlink(missing_ok=True)
    return sqlite3.connect(db), "sqlite"


def main():
    con, kind = connect()
    schema = (ROOT / "sql/01_schema.sql").read_text(encoding="utf-8")
    if kind == "sqlite":
        con.executescript(schema)
    for table in TABLES:
        df = pd.read_csv(CLEAN / f"{table}.csv")
        for c in DATE_COLS.get(table, []):
            df[c] = pd.to_datetime(df[c], format="mixed", errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
        if "is_late" in df:
            df["is_late"] = df["is_late"].map({True: 1, False: 0, "True": 1, "False": 0})
        df.to_sql(table, con, if_exists="append" if kind == "sqlite" else "replace", index=False)
        print(f"{table:<12} {len(df):>8,} rows loaded")
    if kind == "sqlite":
        con.commit()
        con.close()
    print(f"Done - database: {kind}")


if __name__ == "__main__":
    main()
