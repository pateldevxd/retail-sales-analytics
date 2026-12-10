"""
Step 6 - Airflow ETL pipeline for the Olist retail analytics project.

Runs the whole project every day, in order:

  get_raw_data -> clean_data -> check_data_quality -+-> load_to_database -> run_sql_analysis --+
                                                    +-> build_spark_features -> bigquery? ----+-> pipeline_summary
                                                                              -> upload_to_bigquery

* get_raw_data        downloads the CSVs only if they are missing
* check_data_quality  stops the pipeline if the cleaned data looks wrong
* upload_to_bigquery  runs only when the GCP_PROJECT environment variable is set

Works with Airflow 3.x and 2.x. Set OLIST_PROJECT_DIR if the DAG file is not
inside the project folder (for example when Airflow runs in Docker).
"""
import os
from datetime import datetime, timedelta
from pathlib import Path

try:  # Airflow 3
    from airflow.sdk import dag, task
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:  # Airflow 2
    from airflow.decorators import dag, task
    from airflow.operators.bash import BashOperator

PROJECT_DIR = Path(os.getenv("OLIST_PROJECT_DIR", Path(__file__).resolve().parents[2]))
PY = os.getenv("OLIST_PYTHON", "python")
RAW_FILES = [
    "olist_customers_dataset.csv", "olist_orders_dataset.csv", "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv", "olist_order_reviews_dataset.csv",
    "olist_products_dataset.csv", "olist_sellers_dataset.csv", "product_category_name_translation.csv",
]


def run(script):
    """Bash command that runs one project script from the project folder."""
    return f'cd "{PROJECT_DIR}" && {PY} {script}'


@dag(
    dag_id="olist_sales_pipeline",
    description="Clean Olist data, load SQL database, build Spark features, upload to BigQuery",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"owner": "dev_rojmala", "retries": 1, "retry_delay": timedelta(minutes=5)},
    tags=["olist", "etl", "portfolio"],
)
def olist_sales_pipeline():

    @task
    def get_raw_data():
        missing = [f for f in RAW_FILES if not (PROJECT_DIR / "data/raw" / f).exists()]
        if missing:
            import subprocess
            print(f"{len(missing)} raw files missing - downloading")
            subprocess.run([PY, "src/download_data.py"], cwd=PROJECT_DIR, check=True)
        else:
            print("All raw files present - skipping download")

    clean_data = BashOperator(task_id="clean_data", bash_command=run("src/clean_data.py"))

    @task
    def check_data_quality():
        """Fail the run if the cleaned data is empty, duplicated or out of range."""
        import pandas as pd

        clean = PROJECT_DIR / "data/clean"
        orders = pd.read_csv(clean / "orders.csv")
        items = pd.read_csv(clean / "order_items.csv")
        reviews = pd.read_csv(clean / "reviews.csv")

        checks = {
            "orders table has rows": len(orders) > 90_000,
            "order_id is unique": orders["order_id"].is_unique,
            "one review per order": reviews["order_id"].is_unique,
            "review scores are 1-5": reviews["review_score"].between(1, 5).all(),
            "prices are positive": (items["price"] > 0).all(),
            "every item has an order": items["order_id"].isin(orders["order_id"]).all(),
        }
        for name, ok in checks.items():
            print(f"{'PASS' if ok else 'FAIL'}  {name}")
        failed = [n for n, ok in checks.items() if not ok]
        if failed:
            raise ValueError(f"Data quality checks failed: {failed}")
        return {"orders": len(orders), "items": len(items)}

    load_to_database = BashOperator(task_id="load_to_database", bash_command=run("src/load_to_db.py"))
    run_sql_analysis = BashOperator(task_id="run_sql_analysis", bash_command=run("src/run_sql_analysis.py"))
    build_spark_features = BashOperator(task_id="build_spark_features",
                                        bash_command=run("spark/process_orders.py"))

    @task.short_circuit(ignore_downstream_trigger_rules=False)  # skip only the upload, not the summary
    def bigquery_configured():
        configured = bool(os.getenv("GCP_PROJECT"))
        print("GCP_PROJECT set - uploading to BigQuery" if configured
              else "GCP_PROJECT not set - skipping BigQuery upload")
        return configured

    upload_to_bigquery = BashOperator(task_id="upload_to_bigquery",
                                      bash_command=run("cloud/load_to_bigquery.py"))

    @task(trigger_rule="none_failed")
    def pipeline_summary(stats):
        features = PROJECT_DIR / "data/features"
        print(f"Orders: {stats['orders']:,} | items: {stats['items']:,}")
        for f in sorted(features.glob("*.csv")):
            print(f"feature table {f.name}: {f.stat().st_size / 1e6:.1f} MB")

    quality = check_data_quality()
    get_raw_data() >> clean_data >> quality
    quality >> load_to_database >> run_sql_analysis
    quality >> build_spark_features >> bigquery_configured() >> upload_to_bigquery
    [run_sql_analysis, upload_to_bigquery] >> pipeline_summary(quality)


olist_sales_pipeline()
