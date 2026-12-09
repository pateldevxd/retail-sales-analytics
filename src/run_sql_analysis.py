"""
Step 2b - Run the business queries in sql/02_business_queries.sql.

Saves each result to reports/sql_results/<name>.csv and writes
reports/sql_findings.md with every query's result table.

Run from the project folder (after src/load_to_db.py):  python src/run_sql_analysis.py
"""
import os
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/sql_results"
OUT.mkdir(parents=True, exist_ok=True)

sql = (ROOT / "sql/02_business_queries.sql").read_text(encoding="utf-8")
blocks = re.split(r"^-- name: (\w+)\s*$", sql, flags=re.M)[1:]
queries = dict(zip(blocks[0::2], blocks[1::2]))

url = os.getenv("DATABASE_URL")
if url:
    from sqlalchemy import create_engine
    con = create_engine(url)
else:
    con = sqlite3.connect(os.getenv("OLIST_DB", ROOT / "data/olist.db"))

md = ["# SQL Analysis Results\n", "Queries: [sql/02_business_queries.sql](../sql/02_business_queries.sql)\n"]
for name, query in queries.items():
    question = next((l[3:].strip() for l in query.splitlines() if l.startswith("-- Q")), name)
    df = pd.read_sql_query(query.strip().rstrip(";"), con)
    df.to_csv(OUT / f"{name}.csv", index=False)
    md += [f"## {question}\n", df.to_markdown(index=False, floatfmt=",.2f").replace(" nan ", "     "), ""]
    print(f"{name:<24} {len(df):>3} rows")

(ROOT / "reports/sql_findings.md").write_text("\n".join(md), encoding="utf-8")
print("Saved results to reports/sql_results and reports/sql_findings.md")
