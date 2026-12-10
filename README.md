# Retail Sales Analytics & Demand Forecasting

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-4479A1?logo=postgresql&logoColor=white)
![PySpark](https://img.shields.io/badge/PySpark-E25A1C?logo=apachespark&logoColor=white)
![BigQuery](https://img.shields.io/badge/BigQuery-669DF6?logo=googlebigquery&logoColor=white)
![Airflow](https://img.shields.io/badge/Airflow-017CEE?logo=apacheairflow&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?logo=powerbi&logoColor=black)

End-to-end data analytics project on **~100,000 real e-commerce orders** from Olist, a Brazilian marketplace (Sep 2016 - Oct 2018): from raw CSVs to a SQL database, Spark feature tables, a cloud warehouse, an automated pipeline, machine learning models and a BI dashboard.

## Key results
| Question | Answer |
|---|---|
| Is the business growing? | Monthly revenue grew **2.4x** from 2017 to 2018, peaking on **Black Friday 2017 (R$ 988K)** |
| What hurts customer satisfaction most? | **Late delivery**: reviews fall from **4.3 to 1.7 stars** when orders arrive 6+ days late |
| Do customers come back? | Only **3%** do, but they spend **1.9x more**. Fewer than 1% return in the month after their first order |
| Where is the money? | **Sao Paulo = 38%** of revenue; the **top 10 of 74 categories = 62%** |
| Can we forecast weekly demand? | Yes, with **6% lower error** than a 4-week moving average (27.3% vs 29.1% WAPE) |
| Can we spot future repeat buyers? | Partly: the model's **top 10% return 1.8x** more often than average (AUC 0.57) |

![Review score by delivery timing](reports/figures/06_delay_vs_review.png)

## Architecture
```mermaid
flowchart LR
    A[Olist CSVs<br/>9 tables] --> B[Python cleaning<br/>+ quality report]
    B --> C[(SQLite / PostgreSQL)]
    C --> D[SQL business queries]
    B --> E[PySpark<br/>feature tables]
    E --> F[(Google BigQuery<br/>partitioned + clustered)]
    E --> G[Scikit-learn models<br/>forecast + repeat buyers]
    B --> H[EDA notebook]
    F --> I[Power BI dashboard]
    G --> I
    J{Apache Airflow<br/>daily DAG} -.orchestrates.-> B & C & E & F
```

## Tools used
| Step | Tools |
|---|---|
| Data cleaning | Python, Pandas |
| Database & SQL | SQLite (schema and queries are PostgreSQL/MySQL compatible) |
| Exploratory analysis | Jupyter, Matplotlib |
| Big data | PySpark |
| Cloud | Google BigQuery (tested locally with DuckDB) |
| ETL pipeline | Apache Airflow 3 |
| Machine learning | Scikit-learn (gradient boosting) |
| Dashboard | Power BI, DAX |
| Version control | Git, GitHub |

## 1. Data cleaning
[`src/clean_data.py`](src/clean_data.py) parses dates, translates categories to English, fixes column typos, removes invalid payments and duplicate reviews, strips line breaks from review text and joins everything into one 112K-row analysis table. Every step is logged in the [data quality report](reports/data_quality_report.md).

## 2. SQL analysis
8 business queries in [`sql/02_business_queries.sql`](sql/02_business_queries.sql) using CTEs, window functions (`LAG`, `RANK`, `SUM OVER`), `CASE` and `HAVING`. Results: [reports/sql_findings.md](reports/sql_findings.md).

- **Late delivery kills reviews:** orders that arrive on time or early average **4.2-4.3 stars**, but orders 6+ days late drop to **1.7-1.8 stars**, and over 3 in 4 of them get a bad review (1-2 stars).
- **Almost no one comes back:** only **3%** of customers order again, yet repeat customers spend **~1.9x more** (R$ 260 vs R$ 138).
- **Sao Paulo dominates:** SP brings **38%** of revenue with the fastest delivery (8.8 days). Customers in the North wait up to 29 days.
- **Top categories:** health & beauty (9.3% of revenue), watches & gifts (8.8%) and bed/bath/table (7.7%).
- **Payments:** 77% of orders use credit card, paid in 3.5 installments on average.
- **Growth:** monthly revenue grew from R$ 112K (Jan 2017) to R$ 0.84-0.98M per month in 2018, with a Black Friday peak in Nov 2017.

## 3. Exploratory analysis
Notebook: [01_eda.ipynb](notebooks/01_eda.ipynb) (8 charts in [reports/figures](reports/figures)).

![Monthly revenue](reports/figures/01_monthly_revenue.png)

- Monday is the busiest day and 76% of orders come in between 10:00 and 22:00 ([heatmap](reports/figures/02_weekday_hour_heatmap.png))
- The top 10 of 74 categories bring 62% of revenue ([chart](reports/figures/03_top_categories.png))
- Median delivery is 10 days; 90% of orders arrive within 23 days ([chart](reports/figures/05_delivery_time_distribution.png))
- 67% of credit card orders are paid in installments

## 4. Big data processing (PySpark)
`spark/process_orders.py` joins 112K order items with orders, products, customers, reviews and payments in Spark, then builds:

| Table | Rows | What it holds | Used for |
|---|---|---|---|
| `daily_category_sales` | 54,020 | Revenue and orders per day for each of 74 categories (zero-filled), with day of week, weekend, Black Friday week, 1-day and 7-day lags, 7- and 28-day rolling averages | Demand forecasting |
| `customer_features` | 94,983 | Recency, frequency, monetary value, average review and delivery time, first-order details, favourite category | Repeat-customer model |
| `seller_summary` | 3,053 | Orders, revenue, average review, late-delivery rate, revenue rank | Seller performance |

Spark techniques used: multi-table joins, caching, `groupBy` aggregations, calendar generation with `sequence` + `explode`, `crossJoin` to fill missing days, and window functions (`lag`, rolling `avg` over `rowsBetween`, `row_number`, `dense_rank`).

## 5. Cloud (Google BigQuery)
`cloud/load_to_bigquery.py` uploads all 10 tables to a BigQuery dataset. `cloud/bigquery_analysis.sql` then:
- builds a `fact_sales` table **partitioned by month and clustered by category and state**, so queries scan less data
- calculates monthly KPIs with `LAG` and `SAFE_DIVIDE`
- runs a **cohort retention** analysis (`DATE_TRUNC`, `DATE_DIFF`, `COUNTIF`)
- builds **RFM segments** with `NTILE`
- creates a view for the Power BI dashboard

The same SQL is tested locally with DuckDB (`cloud/test_sql_locally.py`):
- **Retention is under 1%** one month after the first purchase in every cohort, and only 2-4% of 2017 customers came back within a year.
- **RFM:** 22% of customers are "lost big spenders" (avg R$ 269, no order in ~11 months), a clear win-back target. Only 3% are loyal repeat buyers.

## 6. ETL pipeline (Apache Airflow)
`airflow/dags/olist_sales_pipeline.py` runs everything daily: download (only if missing) -> clean -> **data quality checks** -> SQL database and analysis, and in parallel Spark features -> BigQuery upload (skipped automatically when no Google Cloud project is set) -> summary.

Tested end to end with Airflow 3.4: all 6 quality checks pass and every task succeeds. Setup: [airflow/README.md](airflow/README.md).

## 7. Machine learning (Scikit-learn)
Both models use **time-based splits** (train on the past, test on later months) and are compared with simple baselines. Notebook: [02_ml_models.ipynb](notebooks/02_ml_models.ipynb).

**A. Weekly demand forecast per category** (gradient boosting, top 30 categories = 94% of revenue)

| Method (test: Jun-Aug 2018) | Error (WAPE) |
|---|---|
| **Gradient boosting model** | **27.3%** |
| Last 4-week average | 29.1% |
| Last 12-week average | 30.3% |
| Same as last week | 32.4% |

For total weekly revenue the error falls from 18.0% to 13.3%, and the model wins in 20 of 30 categories. The gain is modest: on the validation months it only tied the baseline.

![Forecast vs actual](reports/figures/09_forecast_vs_actual.png)

**B. Will a new customer buy again?** (gradient boosting classifier, first-order features only to avoid leakage)
- ROC-AUC **0.57**: first-order data only weakly predicts a return, which is itself a finding.
- The top 10% of scored customers return **1.8x** more often than average: a better target list for retention campaigns.
- Strongest signal is the first category: fashion bags (7.0%), bed/bath/table (5.8%) and furniture (5.7%) buyers return far more than electronics (2.4%) or games (1.8%) buyers.

## 8. Dashboard (Power BI)
`src/build_dashboard_data.py` builds a **star schema** (2 fact tables, 4 dimension tables incl. a date table and RFM customer segments). [`dashboard/measures.dax`](dashboard/measures.dax) has 25+ DAX measures: time intelligence (MoM, YoY, YTD, rolling 3 months), per-order delivery and review metrics with `SUMMARIZE`/`AVERAGEX`, repeat rate with `TREATAS`, category ranking with `RANKX`, and forecast error. Four pages: Executive overview, Delivery & satisfaction, Customers, Forecast. See the [build guide](dashboard/BUILD_GUIDE.md).

> Status: data model, measures and theme are ready; the `.pbix` file and page screenshots are being added.

## Project structure
```
retail-sales-analytics/
├── data/raw/          original CSVs (not in Git)
├── data/clean/        cleaned tables + sales_master.csv (not in Git)
├── src/               download_data.py, clean_data.py, load_to_db.py, run_sql_analysis.py
├── sql/               01_schema.sql, 02_business_queries.sql
├── notebooks/         01_eda.ipynb, 02_ml_models.ipynb (charts in reports/figures)
├── spark/             process_orders.py (feature tables in data/features)
├── cloud/             BigQuery loader, BigQuery SQL, local DuckDB test
├── airflow/           dags/olist_sales_pipeline.py + setup guide
├── dashboard/         measures.dax, olist_theme.json, BUILD_GUIDE.md (+ .pbix and screenshots)
└── reports/           data quality report and findings
```

## How to run
```bash
pip install -r requirements.txt
python src/download_data.py     # or: kaggle datasets download olistbr/brazilian-ecommerce -p data/raw --unzip
python src/clean_data.py
python src/load_to_db.py        # builds data/olist.db (SQLite) - or set DATABASE_URL for PostgreSQL/MySQL
python src/run_sql_analysis.py  # runs sql/02_business_queries.sql
python spark/process_orders.py  # PySpark feature tables -> data/features (needs Java 17+)
python cloud/test_sql_locally.py   # check the BigQuery SQL locally with DuckDB
python cloud/load_to_bigquery.py   # upload to BigQuery (set GCP_PROJECT first, see the script)
python src/build_dashboard_data.py # star schema CSVs for Power BI -> dashboard/data
```

## Dataset
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) - licensed CC BY-NC-SA 4.0.

---
**Author:** Dev Rojmala
