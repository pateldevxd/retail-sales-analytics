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
├── notebooks/         EDA and forecasting notebooks
├── spark/             PySpark processing
├── airflow/dags/      ETL pipeline
├── dashboard/         Power BI file + screenshots
└── reports/           data quality report and findings
```

## How to run
```bash
pip install -r requirements.txt
python src/download_data.py     # or: kaggle datasets download olistbr/brazilian-ecommerce -p data/raw --unzip
python src/clean_data.py
python src/load_to_db.py        # builds data/olist.db (SQLite) - or set DATABASE_URL for PostgreSQL/MySQL
python src/run_sql_analysis.py  # runs sql/02_business_queries.sql
```

## Progress
- [x] Step 1 - Data download and cleaning ([report](reports/data_quality_report.md))
- [x] Step 2 - SQL analysis ([queries](sql/02_business_queries.sql), [results](reports/sql_findings.md))
- [ ] Step 3 - Exploratory analysis (EDA)
- [ ] Step 4 - PySpark processing
- [ ] Step 5 - BigQuery
- [ ] Step 6 - Airflow ETL pipeline
- [ ] Step 7 - Machine learning (forecasting + repeat customers)
- [ ] Step 8 - Power BI dashboard

## First findings
- 99,441 orders, 96,096 unique customers, 3,095 sellers
- R$ 15.4 million revenue from delivered orders (price + freight)
- Average delivery takes 12.6 days; 8.1% of delivered orders arrive late
- Average review score: 4.07 / 5
- Top categories by revenue: health & beauty, watches & gifts, bed/bath/table, sports & leisure, computer accessories

## SQL findings
- **Late delivery kills reviews:** orders that arrive on time or early average **4.2-4.3 stars**, but orders 6+ days late drop to **1.7-1.8 stars**, and over 3 in 4 of them get a bad review (1-2 stars).
- **Almost no one comes back:** only **3%** of customers order again, yet repeat customers spend **~1.9x more** (R$ 260 vs R$ 138).
- **Sao Paulo dominates:** SP brings **38%** of revenue with the fastest delivery (8.8 days). Customers in the North wait up to 28 days.
- **Top categories:** health & beauty (9.3% of revenue), watches & gifts (8.8%) and bed/bath/table (7.7%).
- **Payments:** 77% of orders use credit card, paid in 3.5 installments on average.
- **Growth:** monthly revenue grew from R$ 112K (Jan 2017) to R$ 0.84-0.98M per month in 2018, with a Black Friday peak in Nov 2017.

## Dataset
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) - licensed CC BY-NC-SA 4.0.

---
Author: Dev Rojmala
