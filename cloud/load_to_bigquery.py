"""
Step 5a - Upload the cleaned tables and feature tables to Google BigQuery.

Setup (one time, free BigQuery sandbox - no credit card needed):
  1. Create a project at https://console.cloud.google.com and enable the BigQuery API
  2. Install the Google Cloud CLI, then run:  gcloud auth application-default login
  3. pip install google-cloud-bigquery pandas-gbq db-dtypes
  4. set GCP_PROJECT=your-project-id          (Windows)
     export GCP_PROJECT=your-project-id       (Mac/Linux)

Run from the project folder (after clean_data.py and spark/process_orders.py):
  python cloud/load_to_bigquery.py
"""
import os
import sys
from pathlib import Path

from google.cloud import bigquery

ROOT = Path(__file__).resolve().parents[1]
PROJECT = os.getenv("GCP_PROJECT")
DATASET = os.getenv("BQ_DATASET", "olist")
LOCATION = os.getenv("BQ_LOCATION", "EU")

TABLES = {
    # table name in BigQuery: local CSV file
    "customers": "data/clean/customers.csv",
    "sellers": "data/clean/sellers.csv",
    "products": "data/clean/products.csv",
    "orders": "data/clean/orders.csv",
    "order_items": "data/clean/order_items.csv",
    "payments": "data/clean/payments.csv",
    "reviews": "data/clean/reviews.csv",
    "daily_category_sales": "data/features/daily_category_sales.csv",
    "customer_features": "data/features/customer_features.csv",
    "seller_summary": "data/features/seller_summary.csv",
}


def main():
    if not PROJECT:
        sys.exit("Set the GCP_PROJECT environment variable to your Google Cloud project id first.")

    client = bigquery.Client(project=PROJECT, location=LOCATION)
    dataset = bigquery.Dataset(f"{PROJECT}.{DATASET}")
    dataset.location = LOCATION
    client.create_dataset(dataset, exists_ok=True)
    print(f"Dataset {PROJECT}.{DATASET} ready ({LOCATION})")

    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        autodetect=True,                                   # infer column types
        allow_quoted_newlines=True,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # safe to re-run
    )

    for table, path in TABLES.items():
        file = ROOT / path
        if not file.exists():
            print(f"skip {table:<22} ({path} not found)")
            continue
        with open(file, "rb") as f:
            job = client.load_table_from_file(f, f"{PROJECT}.{DATASET}.{table}", job_config=job_config)
        job.result()  # wait for the load to finish
        rows = client.get_table(job.destination).num_rows
        print(f"loaded {table:<22} {rows:>8,} rows")

    print("Done. Next: run cloud/bigquery_analysis.sql in the BigQuery console.")


if __name__ == "__main__":
    main()
