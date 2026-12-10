"""
Step 4 - Process the full order history with PySpark.

Reads the cleaned tables from data/clean, joins them in Spark and builds
three feature tables in data/features:

  daily_category_sales.csv  one row per day and category, with calendar,
                            lag and rolling-average features (for forecasting)
  customer_features.csv     one row per customer: RFM, satisfaction and
                            delivery experience (for the repeat-customer model)
  seller_summary.csv        one row per seller: sales, reviews, late deliveries

Run from the project folder:  python spark/process_orders.py
Needs Java 17+ and `pip install pyspark`.
"""
from pathlib import Path

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

ROOT = Path(__file__).resolve().parents[1]
CLEAN, OUT = ROOT / "data/clean", ROOT / "data/features"
OUT.mkdir(parents=True, exist_ok=True)

spark = (SparkSession.builder
         .appName("olist-feature-engineering")
         .master("local[*]")
         .config("spark.sql.shuffle.partitions", "16")
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.ui.showConsoleProgress", "false")
         .config("spark.sql.execution.arrow.pyspark.enabled", "false")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")


def read(name):
    return (spark.read.option("header", True).option("inferSchema", True)
            .option("escape", '"').csv(str(CLEAN / f"{name}.csv")))


def save(df, name):
    # Small aggregated results: write one CSV with pandas (works on Windows without Hadoop winutils)
    pdf = df.toPandas()
    pdf.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name:<22} {len(pdf):>8,} rows x {pdf.shape[1]} columns")


# ---------- 1. Load ----------
orders = read("orders").withColumn("order_date", F.to_date("order_purchase_timestamp"))
items = read("order_items")
products = read("products").select("product_id", "category")
customers = read("customers")
reviews = read("reviews").select("order_id", "review_score")
payments = read("payments")

# Keep real sales: drop canceled and unavailable orders
valid = orders.filter(~F.col("order_status").isin("canceled", "unavailable"))

sales = (items.join(valid, "order_id")
         .join(products, "product_id", "left")
         .join(customers, "customer_id", "left")
         .join(reviews, "order_id", "left")
         .cache())
print(f"Joined item-level sales: {sales.count():,} rows, {sales.rdd.getNumPartitions()} partitions")

# ---------- 2. Daily sales per category, with forecasting features ----------
daily = (sales.groupBy("order_date", "category")
         .agg(F.countDistinct("order_id").alias("orders"),
              F.count("*").alias("items"),
              F.round(F.sum("price"), 2).alias("revenue")))

# Fill days with no sales so lags and rolling windows line up
bounds = daily.agg(F.min("order_date").alias("start"), F.max("order_date").alias("end"))
calendar = bounds.select(F.explode(F.sequence("start", "end")).alias("order_date"))
grid = calendar.crossJoin(daily.select("category").distinct())
daily = (grid.join(daily, ["order_date", "category"], "left")
         .fillna(0, subset=["orders", "items", "revenue"]))

w = Window.partitionBy("category").orderBy("order_date")
daily = (daily
         .withColumn("day_of_week", F.dayofweek("order_date"))          # 1 = Sunday
         .withColumn("is_weekend", F.col("day_of_week").isin(1, 7).cast("int"))
         .withColumn("month", F.month("order_date"))
         .withColumn("is_black_friday_week",
                     ((F.month("order_date") == 11) & (F.dayofmonth("order_date").between(20, 30))).cast("int"))
         .withColumn("revenue_lag_1", F.lag("revenue", 1).over(w))
         .withColumn("revenue_lag_7", F.lag("revenue", 7).over(w))
         .withColumn("revenue_avg_7d", F.round(F.avg("revenue").over(w.rowsBetween(-7, -1)), 2))
         .withColumn("revenue_avg_28d", F.round(F.avg("revenue").over(w.rowsBetween(-28, -1)), 2))
         .orderBy("category", "order_date"))
save(daily, "daily_category_sales")

# ---------- 3. Customer features (RFM + experience) ----------
end_date = valid.agg(F.max("order_date")).first()[0]

order_level = (sales.groupBy("customer_unique_id", "order_id", "order_date", "customer_state")
               .agg(F.sum("price").alias("order_value"),
                    F.first("review_score", ignorenulls=True).alias("review_score"),
                    F.first("delivery_days", ignorenulls=True).alias("delivery_days"),
                    F.first("is_late", ignorenulls=True).alias("is_late")))

pay = (payments.groupBy("order_id")
       .agg(F.max("payment_installments").alias("installments"),
            F.first("payment_type").alias("payment_type")))

fav = (sales.groupBy("customer_unique_id", "category").agg(F.sum("price").alias("spend"))
       .withColumn("rn", F.row_number().over(Window.partitionBy("customer_unique_id").orderBy(F.desc("spend"))))
       .filter("rn = 1").select("customer_unique_id", F.col("category").alias("favourite_category")))

wc = Window.partitionBy("customer_unique_id").orderBy("order_date")
first_orders = (order_level.withColumn("n", F.row_number().over(wc)).filter("n = 1")
                .join(pay, "order_id", "left")
                .select("customer_unique_id",
                        F.col("order_value").alias("first_order_value"),
                        F.col("review_score").alias("first_review_score"),
                        F.col("delivery_days").alias("first_delivery_days"),
                        F.col("is_late").cast("int").alias("first_order_late"),
                        F.col("installments").alias("first_installments"),
                        F.col("payment_type").alias("first_payment_type")))

customers_f = (order_level.groupBy("customer_unique_id")
               .agg(F.first("customer_state").alias("state"),
                    F.min("order_date").alias("first_purchase"),
                    F.max("order_date").alias("last_purchase"),
                    F.countDistinct("order_id").alias("frequency"),
                    F.round(F.sum("order_value"), 2).alias("monetary"),
                    F.round(F.avg("review_score"), 2).alias("avg_review"),
                    F.round(F.avg("delivery_days"), 1).alias("avg_delivery_days"))
               .withColumn("recency_days", F.datediff(F.lit(end_date), "last_purchase"))
               .withColumn("is_repeat", (F.col("frequency") > 1).cast("int"))
               .join(first_orders, "customer_unique_id", "left")
               .join(fav, "customer_unique_id", "left"))
save(customers_f, "customer_features")

# ---------- 4. Seller summary ----------
sellers = (sales.groupBy("seller_id")
           .agg(F.countDistinct("order_id").alias("orders"),
                F.round(F.sum("price"), 2).alias("revenue"),
                F.round(F.avg("review_score"), 2).alias("avg_review"),
                F.round(100 * F.avg(F.col("is_late").cast("int")), 1).alias("late_pct"),
                F.countDistinct("category").alias("categories"))
           .withColumn("revenue_rank", F.dense_rank().over(Window.orderBy(F.desc("revenue"))))
           .orderBy("revenue_rank"))
save(sellers, "seller_summary")

spark.stop()
print("Done -> data/features")
