# Retail Sales Analytics & Demand Forecasting (Olist)

End-to-end data analyst project on **~100,000 real e-commerce orders** from Olist, a Brazilian marketplace (Sep 2016 - Oct 2018).

**Business questions**
1. Which product categories and regions drive revenue, and how is it growing?
2. How do delivery delays affect customer review scores?
3. Which customers come back, and which don't?
4. How much will each category sell next month?

## Tools used
| Step | Tools |
|---|---|
| Data cleaning | Python (Pandas), Excel Power Query |
| Database & SQL | PostgreSQL / MySQL |
| Big data | PySpark |
| Cloud | Google BigQuery |
| ETL pipeline | Apache Airflow |
| Exploratory analysis | Matplotlib, Seaborn, Jupyter |
| Machine learning | Scikit-learn |
| Dashboard | Power BI (DAX) / Tableau |
| Version control | Git & GitHub |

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

## Progress
- [x] Step 1 - Data download and cleaning ([report](reports/data_quality_report.md))
- [x] Step 2 - SQL analysis ([queries](sql/02_business_queries.sql), [results](reports/sql_findings.md))
- [x] Step 3 - Exploratory analysis ([notebook](notebooks/01_eda.ipynb))
- [x] Step 4 - PySpark processing ([job](spark/process_orders.py))
- [x] Step 5 - BigQuery ([loader](cloud/load_to_bigquery.py), [SQL](cloud/bigquery_analysis.sql), [local preview](reports/bigquery_preview.md))
- [x] Step 6 - Airflow ETL pipeline ([DAG](airflow/dags/olist_sales_pipeline.py), [how to run](airflow/README.md))
- [x] Step 7 - Machine learning ([notebook](notebooks/02_ml_models.ipynb))
- [ ] Step 8 - Power BI dashboard: data model, DAX measures and theme ready ([build guide](dashboard/BUILD_GUIDE.md)); `.pbix` and screenshots to add

## First findings
- 99,441 orders, 96,096 unique customers, 3,095 sellers
- R$ 15.4 million revenue from delivered orders (price + freight)
- Average delivery takes 12.6 days; 8.1% of delivered orders arrive late
- Average review score: 4.07 / 5
- Top categories by revenue: health & beauty, watches & gifts, bed/bath/table, sports & leisure, computer accessories

## Highlights from the EDA

![Monthly revenue](reports/figures/01_monthly_revenue.png)

![Review score by delivery timing](reports/figures/06_delay_vs_review.png)

- Monday is the busiest day and 76% of orders come in between 10:00 and 22:00 ([heatmap](reports/figures/02_weekday_hour_heatmap.png))
- The top 10 of 74 categories bring 62% of revenue ([chart](reports/figures/03_top_categories.png))
- Median delivery is 10 days; 90% of orders arrive within 23 days ([chart](reports/figures/05_delivery_time_distribution.png))
- 67% of credit card orders are paid in installments

## Machine learning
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

## Power BI dashboard
`src/build_dashboard_data.py` builds a **star schema** (2 fact tables, 4 dimension tables incl. a date table and RFM customer segments). [`dashboard/measures.dax`](dashboard/measures.dax) has 25+ DAX measures: time intelligence (MoM, YoY, YTD, rolling 3 months), per-order delivery and review metrics with `SUMMARIZE`/`AVERAGEX`, repeat rate with `TREATAS`, category ranking with `RANKX`, and forecast error. Four pages: Executive overview, Delivery & satisfaction, Customers, Forecast. See the [build guide](dashboard/BUILD_GUIDE.md).

## PySpark feature tables
`spark/process_orders.py` joins 112K order items with orders, products, customers, reviews and payments in Spark, then builds:

| Table | Rows | What it holds | Used for |
|---|---|---|---|
| `daily_category_sales` | 54,020 | Revenue and orders per day for each of 74 categories (zero-filled), with day of week, weekend, Black Friday week, 1-day and 7-day lags, 7- and 28-day rolling averages | Demand forecasting |
| `customer_features` | 94,983 | Recency, frequency, monetary value, average review and delivery time, first-order details, favourite category | Repeat-customer model |
| `seller_summary` | 3,053 | Orders, revenue, average review, late-delivery rate, revenue rank | Seller performance |

Spark techniques used: multi-table joins, caching, `groupBy` aggregations, calendar generation with `sequence` + `explode`, `crossJoin` to fill missing days, and window functions (`lag`, rolling `avg` over `rowsBetween`, `row_number`, `dense_rank`).

## BigQuery
`cloud/load_to_bigquery.py` uploads all 10 tables to a BigQuery dataset. `cloud/bigquery_analysis.sql` then:
- builds a `fact_sales` table **partitioned by month and clustered by category and state**, so queries scan less data
- calculates monthly KPIs with `LAG` and `SAFE_DIVIDE`
- runs a **cohort retention** analysis (`DATE_TRUNC`, `DATE_DIFF`, `COUNTIF`)
- builds **RFM segments** with `NTILE`
- creates a view for the Power BI dashboard

The same SQL is tested locally with DuckDB (`cloud/test_sql_locally.py`):
- **Retention is under 1%** one month after the first purchase in every cohort, and only 2-4% of 2017 customers came back within a year.
- **RFM:** 22% of customers are "lost big spenders" (avg R$ 269, no order in ~11 months), a clear win-back target. Only 3% are loyal repeat buyers.

## Airflow pipeline
`airflow/dags/olist_sales_pipeline.py` runs everything daily: download (only if missing) -> clean -> **data quality checks** -> SQL database and analysis, and in parallel Spark features -> BigQuery upload (skipped automatically when no Google Cloud project is set) -> summary.

Tested end to end with Airflow 3.4: all 6 quality checks pass and every task succeeds. Setup: [airflow/README.md](airflow/README.md).

## SQL findings
- **Late delivery kills reviews:** orders that arrive on time or early average **4.2-4.3 stars**, but orders 6+ days late drop to **1.7-1.8 stars**, and over 3 in 4 of them get a bad review (1-2 stars).
- **Almost no one comes back:** only **3%** of customers order again, yet repeat customers spend **~1.9x more** (R$ 260 vs R$ 138).
- **Sao Paulo dominates:** SP brings **38%** of revenue with the fastest delivery (8.8 days). Customers in the North wait up to 29 days.
- **Top categories:** health & beauty (9.3% of revenue), watches & gifts (8.8%) and bed/bath/table (7.7%).
- **Payments:** 77% of orders use credit card, paid in 3.5 installments on average.
- **Growth:** monthly revenue grew from R$ 112K (Jan 2017) to R$ 0.84-0.98M per month in 2018, with a Black Friday peak in Nov 2017.

## Dataset
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) - licensed CC BY-NC-SA 4.0.

---
Author: Dev Rojmala
