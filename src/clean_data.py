"""
Step 1 - Data cleaning for the Olist Brazilian E-Commerce dataset.

Reads the raw CSVs from data/raw, checks data quality, cleans each table and
writes analysis-ready files to data/clean plus a report to reports/.

Run from the project folder:  python src/clean_data.py
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN, REPORTS = ROOT / "data/raw", ROOT / "data/clean", ROOT / "reports"
CLEAN.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

report = ["# Data Quality Report\n"]


def log(line=""):
    print(line)
    report.append(line)


# ---------- 1. Load and profile ----------
raw = {name: pd.read_csv(RAW / f) for name, f in FILES.items()}

log("## Raw tables\n")
log("| Table | Rows | Columns | Duplicate rows | Cells missing |")
log("|---|---|---|---|---|")
for name, df in raw.items():
    log(f"| {name} | {len(df):,} | {df.shape[1]} | {df.duplicated().sum():,} | {int(df.isna().sum().sum()):,} |")

log("\n## Missing values by column\n")
for name, df in raw.items():
    miss = df.isna().sum()
    miss = miss[miss > 0]
    for col, n in miss.items():
        log(f"- **{name}.{col}**: {n:,} missing ({n / len(df):.1%})")

# ---------- 2. Clean each table ----------
log("\n## Cleaning steps\n")

# Orders: parse dates, add delivery metrics
orders = raw["orders"].copy()
date_cols = [c for c in orders.columns if c.startswith("order_") and c not in ("order_id", "order_status")]
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")
orders["delivery_days"] = (orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]).dt.total_seconds() / 86400
orders["delay_days"] = (orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]).dt.total_seconds() / 86400
orders["is_late"] = (orders["delay_days"] > 0).where(orders["delay_days"].notna())
orders["purchase_month"] = orders["order_purchase_timestamp"].dt.to_period("M").astype(str)
bad = (orders["order_delivered_customer_date"] < orders["order_purchase_timestamp"]).sum()
log(f"- orders: parsed {len(date_cols)} date columns; added delivery_days, delay_days, is_late, purchase_month "
    f"({bad} orders have a delivery date before the purchase date)")

# Products: translate categories to English, fill missing, fix column typos
products = raw["products"].rename(columns={
    "product_name_lenght": "product_name_length",
    "product_description_lenght": "product_description_length",
})
trans = raw["category_translation"].set_index("product_category_name")["product_category_name_english"]
products["category"] = products["product_category_name"].map(trans)
products["category"] = products["category"].fillna(products["product_category_name"]).fillna("unknown")
num_cols = ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
products[num_cols] = products[num_cols].fillna(products[num_cols].median())
log(f"- products: fixed 'lenght' column typos, translated categories to English, "
    f"{(products['category'] == 'unknown').sum()} products labelled 'unknown', filled size/weight gaps with medians")

# Order items: dates and totals
items = raw["order_items"].copy()
items["shipping_limit_date"] = pd.to_datetime(items["shipping_limit_date"])
items["item_total"] = items["price"] + items["freight_value"]
log("- order_items: parsed shipping_limit_date, added item_total = price + freight_value")

# Payments: drop zero-value 'not_defined' rows
payments = raw["payments"]
before = len(payments)
payments = payments[payments["payment_type"] != "not_defined"].copy()
log(f"- payments: removed {before - len(payments)} rows with payment_type 'not_defined'")

# Reviews: keep the latest review per order
reviews = raw["reviews"].copy()
for c in ("review_creation_date", "review_answer_timestamp"):
    reviews[c] = pd.to_datetime(reviews[c])
for c in ("review_comment_title", "review_comment_message"):
    reviews[c] = reviews[c].str.replace(r"[\r\n]+", " ", regex=True).str.strip()
before = len(reviews)
reviews = reviews.sort_values("review_answer_timestamp").drop_duplicates("order_id", keep="last")
log(f"- reviews: removed line breaks inside comments, kept the latest review per order (removed {before - len(reviews):,} extra reviews)")

# Customers and sellers: tidy text
customers = raw["customers"].copy()
customers["customer_city"] = customers["customer_city"].str.title()
sellers = raw["sellers"].copy()
sellers["seller_city"] = sellers["seller_city"].str.title()
log("- customers, sellers: city names converted to Title Case")

# ---------- 3. Build one analysis table (one row per order item) ----------
pay_per_order = payments.groupby("order_id").agg(
    payment_total=("payment_value", "sum"),
    payment_type=("payment_type", lambda s: s.mode().iat[0]),
    installments=("payment_installments", "max"),
).reset_index()

sales = (items
         .merge(orders, on="order_id", how="left")
         .merge(customers, on="customer_id", how="left")
         .merge(products[["product_id", "category"]], on="product_id", how="left")
         .merge(sellers, on="seller_id", how="left")
         .merge(reviews[["order_id", "review_score"]], on="order_id", how="left")
         .merge(pay_per_order, on="order_id", how="left"))
log(f"\n## Output\n\n- **sales_master.csv**: {len(sales):,} rows x {sales.shape[1]} columns (one row per order item)")

# ---------- 4. Save ----------
for name, df in {"orders": orders, "order_items": items, "payments": payments, "reviews": reviews,
                 "products": products, "customers": customers, "sellers": sellers,
                 "sales_master": sales}.items():
    df.to_csv(CLEAN / f"{name}.csv", index=False)

# ---------- 5. First look ----------
delivered = sales[sales["order_status"] == "delivered"]
log("\n## First look\n")
log(f"- Period: {orders['order_purchase_timestamp'].min():%d %b %Y} to {orders['order_purchase_timestamp'].max():%d %b %Y}")
log(f"- Orders: {orders['order_id'].nunique():,} | Customers: {customers['customer_unique_id'].nunique():,} | Sellers: {len(sellers):,}")
log(f"- Revenue from delivered orders (price + freight): R$ {delivered['item_total'].sum():,.0f}")
log(f"- Average delivery time: {orders['delivery_days'].mean():.1f} days | Late deliveries: {orders['is_late'].dropna().astype(bool).mean():.1%} of delivered orders")
log(f"- Average review score: {reviews['review_score'].mean():.2f} / 5")
top = delivered.groupby("category")["price"].sum().sort_values(ascending=False).head(5)
log("- Top 5 categories by revenue: " + ", ".join(f"{c} (R$ {v:,.0f})" for c, v in top.items()))

(REPORTS / "data_quality_report.md").write_text("\n".join(report), encoding="utf-8")
print("\nSaved cleaned files to data/clean and report to reports/data_quality_report.md")
