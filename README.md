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
├── src/               download_data.py, clean_data.py
├── sql/               SQL analysis queries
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
```

## Progress
- [x] Step 1 - Data download and cleaning ([report](reports/data_quality_report.md))
- [ ] Step 2 - SQL analysis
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

## Dataset
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) - licensed CC BY-NC-SA 4.0.

---
Author: Dev Rojmala
