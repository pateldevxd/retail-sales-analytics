"""
Test cloud/bigquery_analysis.sql on your own computer before running it in BigQuery.

Translates the BigQuery SQL to DuckDB with sqlglot, runs the analysis queries on
the local CSVs and saves the results to reports/bigquery_preview.md.

pip install duckdb sqlglot tabulate
Run from the project folder:  python cloud/test_sql_locally.py
"""
from pathlib import Path

import duckdb
import sqlglot

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect()
for t in ["orders", "order_items", "customers", "products", "reviews"]:
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{ROOT / 'data/clean' / t}.csv', header=true)")
con.execute(f"CREATE TABLE customer_features AS SELECT * FROM "
            f"read_csv_auto('{ROOT / 'data/features/customer_features.csv'}', header=true)")

sql = (ROOT / "cloud/bigquery_analysis.sql").read_text(encoding="utf-8")
sql = sql.replace("`your-project-id.olist.", "").replace("`", "")
statements = sqlglot.transpile(sql, read="bigquery", write="duckdb")
titles = ["fact_sales table", "Monthly KPIs", "Cohort retention (%)", "RFM segments", "Dashboard view"]

md = ["# BigQuery SQL - local preview (DuckDB)\n",
      "Same queries as `cloud/bigquery_analysis.sql`, run locally to check the logic.\n"]
for title, stmt in zip(titles, statements):
    if title in ("fact_sales table", "Dashboard view"):
        con.execute(stmt)          # creates the table / view
        print(f"ok  {title}")
        continue
    df = con.execute(stmt).df()
    md += [f"## {title}\n", df.to_markdown(index=False, floatfmt=",.2f"), ""]
    print(f"ok  {title}: {len(df)} rows")

(ROOT / "reports/bigquery_preview.md").write_text("\n".join(md), encoding="utf-8")
print("Saved reports/bigquery_preview.md")
