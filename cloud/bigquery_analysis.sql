-- =============================================================
-- Step 5b - Analysis in Google BigQuery (GoogleSQL)
-- Run in the BigQuery console after cloud/load_to_bigquery.py.
-- Replace `your-project-id` with your project id (Ctrl+H).
-- =============================================================


-- 1. Fact table: one row per order item, partitioned by month and clustered
--    by category and state so dashboard queries scan less data (= cheaper).
CREATE OR REPLACE TABLE `your-project-id.olist.fact_sales`
PARTITION BY DATE_TRUNC(order_date, MONTH)
CLUSTER BY category, customer_state AS
SELECT
  i.order_id,
  i.order_item_id,
  DATE(o.order_purchase_timestamp)          AS order_date,
  o.order_status,
  c.customer_unique_id,
  c.customer_state,
  p.category,
  i.seller_id,
  i.price,
  i.freight_value,
  o.delivery_days,
  o.delay_days,
  o.is_late,
  r.review_score
FROM `your-project-id.olist.order_items` AS i
JOIN `your-project-id.olist.orders`      AS o USING (order_id)
JOIN `your-project-id.olist.customers`   AS c USING (customer_id)
LEFT JOIN `your-project-id.olist.products` AS p USING (product_id)
LEFT JOIN `your-project-id.olist.reviews`  AS r USING (order_id)
WHERE o.order_status NOT IN ('canceled', 'unavailable');


-- 2. Monthly KPIs with month-over-month growth
SELECT
  DATE_TRUNC(order_date, MONTH)                               AS month,
  COUNT(DISTINCT order_id)                                    AS orders,
  ROUND(SUM(price), 2)                                        AS revenue,
  ROUND(SAFE_DIVIDE(SUM(price), COUNT(DISTINCT order_id)), 2) AS avg_order_value,
  ROUND(100 * SAFE_DIVIDE(
          SUM(price) - LAG(SUM(price)) OVER (ORDER BY DATE_TRUNC(order_date, MONTH)),
          LAG(SUM(price)) OVER (ORDER BY DATE_TRUNC(order_date, MONTH))), 1) AS revenue_growth_pct
FROM `your-project-id.olist.fact_sales`
WHERE order_date BETWEEN '2017-01-01' AND '2018-08-31'
GROUP BY month
ORDER BY month;


-- 3. Customer cohort retention: of the customers who first bought in a month,
--    how many bought again 1, 2, 3... months later?
--    Note: the data ends in Oct 2018, so 12-month retention is cut short for 2018 cohorts.
WITH first_purchase AS (
  SELECT customer_unique_id, DATE_TRUNC(MIN(order_date), MONTH) AS cohort_month
  FROM `your-project-id.olist.fact_sales`
  GROUP BY customer_unique_id
),
activity AS (
  SELECT DISTINCT f.customer_unique_id, fp.cohort_month,
         DATE_DIFF(DATE_TRUNC(f.order_date, MONTH), fp.cohort_month, MONTH) AS months_after
  FROM `your-project-id.olist.fact_sales` AS f
  JOIN first_purchase AS fp USING (customer_unique_id)
)
SELECT
  cohort_month,
  COUNTIF(months_after = 0)                                          AS new_customers,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(months_after = 1), COUNTIF(months_after = 0)), 2) AS retained_m1_pct,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(months_after = 2), COUNTIF(months_after = 0)), 2) AS retained_m2_pct,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(months_after = 3), COUNTIF(months_after = 0)), 2) AS retained_m3_pct,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(months_after BETWEEN 1 AND 12), COUNTIF(months_after = 0)), 2) AS retained_12m_pct
FROM activity
WHERE cohort_month BETWEEN '2017-01-01' AND '2018-06-01'
GROUP BY cohort_month
ORDER BY cohort_month;


-- 4. RFM segmentation: score each customer 1-5 on recency, frequency and spend
WITH rfm AS (
  SELECT
    customer_unique_id,
    recency_days,
    frequency,
    monetary,
    6 - NTILE(5) OVER (ORDER BY recency_days, customer_unique_id) AS r_score,  -- recent = high score; id breaks ties
    NTILE(5) OVER (ORDER BY frequency, customer_unique_id)    AS f_score,
    NTILE(5) OVER (ORDER BY monetary, customer_unique_id)     AS m_score
  FROM `your-project-id.olist.customer_features`
)
SELECT
  CASE
    WHEN frequency > 1 AND r_score >= 4      THEN 'Loyal - active'
    WHEN frequency > 1                       THEN 'Loyal - slipping'
    WHEN r_score >= 4 AND m_score >= 4       THEN 'New big spender'
    WHEN r_score >= 4                        THEN 'New customer'
    WHEN m_score >= 4                        THEN 'Lost big spender'
    ELSE                                          'Lost customer'
  END                                   AS segment,
  COUNT(*)                              AS customers,
  ROUND(AVG(monetary), 2)               AS avg_spend,
  ROUND(AVG(recency_days), 0)           AS avg_days_since_last_order,
  ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM rfm
GROUP BY segment
ORDER BY customers DESC;


-- 5. View for the Power BI dashboard (Step 8): daily KPIs by category and state
CREATE OR REPLACE VIEW `your-project-id.olist.v_dashboard_daily` AS
SELECT
  order_date,
  category,
  customer_state,
  COUNT(DISTINCT order_id)        AS orders,
  SUM(price)                      AS revenue,
  SUM(freight_value)              AS freight,
  AVG(delivery_days)              AS avg_delivery_days,
  AVG(CAST(is_late AS INT64))     AS late_rate,
  AVG(review_score)               AS avg_review
FROM `your-project-id.olist.fact_sales`
GROUP BY order_date, category, customer_state;
