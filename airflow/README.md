# Airflow pipeline

`dags/olist_sales_pipeline.py` runs the whole project once a day:

```
get_raw_data -> clean_data -> check_data_quality --> load_to_database -> run_sql_analysis --------+
                                                 \-> build_spark_features -> bigquery_configured -> upload_to_bigquery
                                                                                                   \-> pipeline_summary
```

| Task | What it does |
|---|---|
| `get_raw_data` | Downloads the Olist CSVs only if they are missing |
| `clean_data` | Runs `src/clean_data.py` |
| `check_data_quality` | 6 checks (row count, unique ids, review range, positive prices, item-order links); fails the run if any check fails |
| `load_to_database` / `run_sql_analysis` | Builds `data/olist.db` and runs the SQL business queries |
| `build_spark_features` | Runs the PySpark job (in parallel with the SQL branch) |
| `bigquery_configured` | Short-circuit: skips the upload when `GCP_PROJECT` is not set |
| `upload_to_bigquery` | Runs `cloud/load_to_bigquery.py` |
| `pipeline_summary` | Prints row counts and feature table sizes |

Schedule: daily, no catch-up, 1 retry after 5 minutes. Tested end to end with Airflow 3.4 (`airflow dags test`): all tasks succeed and the BigQuery upload is skipped when no project is set.

## Run it

Airflow does not run natively on Windows. Use **WSL2 (Ubuntu)** or Docker.

```bash
# inside WSL2, from the project folder
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt "apache-airflow>=3.0"

export AIRFLOW_HOME=~/airflow
export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)/airflow/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export GCP_PROJECT=your-project-id        # optional - enables the BigQuery upload

airflow dags test olist_sales_pipeline    # one full run in the terminal
airflow standalone                        # web UI at http://localhost:8080
```

Optional settings: `OLIST_PROJECT_DIR` (project folder, if the DAG file is copied elsewhere) and `OLIST_PYTHON` (Python used for the scripts).
