"""
Step 8a - Build the data model for the Power BI dashboard.

Creates a star schema in dashboard/data:
  fact_sales.csv          one row per order item (the numbers)
  dim_date.csv            calendar table (mark it as date table in Power BI)
  dim_category.csv        product categories with a readable name and group
  dim_customer.csv        one row per customer with RFM segment
  dim_seller.csv          sellers with city/state
  fact_forecast.csv       model forecast vs actual for the test weeks (Step 7)

Run from the project folder:  python src/build_dashboard_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN, FEAT = ROOT / "data/clean", ROOT / "data/features"
OUT = ROOT / "dashboard/data"
OUT.mkdir(parents=True, exist_ok=True)

sales = pd.read_csv(CLEAN / "sales_master.csv", parse_dates=["order_purchase_timestamp"])
sales = sales[~sales["order_status"].isin(["canceled", "unavailable"])]

# ---------- fact_sales ----------
fact = pd.DataFrame({
    "order_id": sales["order_id"],
    "order_item_id": sales["order_item_id"],
    "order_date": sales["order_purchase_timestamp"].dt.date,
    "order_hour": sales["order_purchase_timestamp"].dt.hour,
    "customer_unique_id": sales["customer_unique_id"],
    "seller_id": sales["seller_id"],
    "category": sales["category"],
    "order_status": sales["order_status"],
    "price": sales["price"].round(2),
    "freight_value": sales["freight_value"].round(2),
    "payment_type": sales["payment_type"],
    "installments": sales["installments"],
    "delivery_days": sales["delivery_days"].round(1),
    "delay_days": sales["delay_days"].round(1),
    "is_late": sales["is_late"].map({True: 1, False: 0, "True": 1, "False": 0}),
    "review_score": sales["review_score"],
})
fact.to_csv(OUT / "fact_sales.csv", index=False)

# ---------- dim_date ----------
dates = pd.date_range("2016-09-01", "2018-10-31", freq="D")
dim_date = pd.DataFrame({
    "date": dates.date,
    "year": dates.year,
    "quarter": "Q" + dates.quarter.astype(str),
    "month_number": dates.month,
    "month": dates.strftime("%b"),
    "year_month": dates.strftime("%Y-%m"),
    "week_start": (dates - pd.to_timedelta(dates.weekday, unit="D")).date,
    "weekday_number": dates.weekday + 1,
    "weekday": dates.strftime("%a"),
    "is_weekend": (dates.weekday >= 5).astype(int),
})
dim_date.to_csv(OUT / "dim_date.csv", index=False)

# ---------- dim_category ----------
GROUPS = {
    "Home": ["bed_bath_table", "furniture_decor", "housewares", "home_appliances", "home_construction",
             "garden_tools", "kitchen_dining_laundry_garden_furniture", "home_comfort", "furniture_living_room",
             "furniture_bedroom", "office_furniture", "small_appliances", "home_appliances_2", "air_conditioning"],
    "Health & beauty": ["health_beauty", "perfumery", "diapers_and_hygiene"],
    "Electronics": ["computers_accessories", "telephony", "electronics", "consoles_games", "audio",
                    "fixed_telephony", "computers", "tablets_printing_image", "pc_gamer"],
    "Fashion": ["watches_gifts", "fashion_bags_accessories", "fashion_shoes", "fashion_male_clothing",
                "fashion_underwear_beach", "fashion_sport", "fashio_female_clothing", "fashion_childrens_clothes"],
    "Sports & leisure": ["sports_leisure", "toys", "cool_stuff", "baby", "musical_instruments", "party_supplies"],
}
lookup = {c: g for g, cats in GROUPS.items() for c in cats}
cats = sorted(fact["category"].dropna().unique())
dim_category = pd.DataFrame({
    "category": cats,
    "category_name": [c.replace("_", " ").capitalize() for c in cats],
    "category_group": [lookup.get(c, "Other") for c in cats],
})
dim_category.to_csv(OUT / "dim_category.csv", index=False)

# ---------- dim_customer with RFM segment ----------
cust = pd.read_csv(FEAT / "customer_features.csv")
r = 6 - pd.qcut(cust["recency_days"].rank(method="first"), 5, labels=False).astype(int) - 1
m = pd.qcut(cust["monetary"].rank(method="first"), 5, labels=False).astype(int) + 1
cust["segment"] = np.select(
    [(cust.frequency > 1) & (r >= 4), cust.frequency > 1, (r >= 4) & (m >= 4), r >= 4, m >= 4],
    ["Loyal - active", "Loyal - slipping", "New big spender", "New customer", "Lost big spender"],
    default="Lost customer")
cust[["customer_unique_id", "state", "first_purchase", "frequency", "monetary", "recency_days",
      "avg_review", "is_repeat", "segment"]].to_csv(OUT / "dim_customer.csv", index=False)

# ---------- dim_seller ----------
sellers = pd.read_csv(CLEAN / "sellers.csv")
sellers[["seller_id", "seller_city", "seller_state"]].to_csv(OUT / "dim_seller.csv", index=False)

# ---------- fact_forecast (from Step 7) ----------
fc = ROOT / "reports/ml_results/forecast_test_predictions.csv"
if fc.exists():
    f = pd.read_csv(fc, parse_dates=["week"])
    f["forecast_week"] = (f["week"] + pd.Timedelta(days=7)).dt.date
    f.rename(columns={"target": "actual"})[["category", "forecast_week", "actual", "forecast", "avg_4w"]] \
        .to_csv(OUT / "fact_forecast.csv", index=False)

for p in sorted(OUT.glob("*.csv")):
    print(f"{p.name:<20} {sum(1 for _ in open(p, encoding='utf-8')) - 1:>8,} rows  {p.stat().st_size / 1e6:5.1f} MB")
