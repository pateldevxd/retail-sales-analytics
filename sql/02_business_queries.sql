-- =============================================================
-- Olist retail analytics - business questions in SQL
-- Standard SQL (CTEs, window functions): PostgreSQL, MySQL 8+, SQLite 3.25+
-- Each query starts with "-- name:" so src/run_sql_analysis.py can run it
-- and save the result to reports/sql_results/<name>.csv
-- =============================================================


-- name: q1_monthly_revenue
-- Q1. How are revenue and orders growing month by month?
-- Only full months are used: Sep-Dec 2016 and Sep-Oct 2018 have almost no orders.
WITH monthly AS (
    SELECT o.purchase_month,
           COUNT(DISTINCT o.order_id)   AS orders,
           SUM(i.price)                 AS revenue
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
      AND o.purchase_month BETWEEN '2017-01' AND '2018-08'
    GROUP BY o.purchase_month
)
SELECT purchase_month,
       orders,
       ROUND(revenue, 2)                                       AS revenue,
       ROUND(revenue / orders, 2)                              AS avg_order_value,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY purchase_month))
             / LAG(revenue) OVER (ORDER BY purchase_month), 1) AS revenue_growth_pct
FROM monthly
ORDER BY purchase_month;


-- name: q2_top_categories
-- Q2. Which 10 product categories bring the most revenue, and what share of the total?
WITH cat AS (
    SELECT p.category,
           COUNT(DISTINCT i.order_id) AS orders,
           SUM(i.price)               AS revenue
    FROM order_items i
    JOIN orders   o ON o.order_id   = i.order_id
    JOIN products p ON p.product_id = i.product_id
    WHERE o.order_status = 'delivered'
    GROUP BY p.category
)
SELECT category,
       orders,
       ROUND(revenue, 2)                                  AS revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 1)   AS revenue_share_pct,
       RANK() OVER (ORDER BY revenue DESC)                AS revenue_rank
FROM cat
ORDER BY revenue DESC
LIMIT 10;


-- name: q3_revenue_by_state
-- Q3. Which customer states spend the most, and how fast do their orders arrive?
WITH order_level AS (               -- one row per order, so delivery stats are not repeated per item
    SELECT o.order_id, c.customer_state, o.delivery_days, o.is_late,
           SUM(i.price) AS order_value
    FROM orders o
    JOIN customers   c ON c.customer_id = o.customer_id
    JOIN order_items i ON i.order_id    = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY o.order_id, c.customer_state, o.delivery_days, o.is_late
)
SELECT customer_state,
       COUNT(*)                          AS orders,
       ROUND(SUM(order_value), 2)        AS revenue,
       ROUND(AVG(order_value), 2)        AS avg_order_value,
       ROUND(AVG(delivery_days), 1)      AS avg_delivery_days,
       ROUND(100.0 * AVG(is_late), 1)    AS late_pct
FROM order_level
GROUP BY customer_state
ORDER BY revenue DESC;


-- name: q4_delay_vs_review
-- Q4. Do late deliveries lead to worse reviews?
SELECT CASE
           WHEN o.delay_days <= -10 THEN '1. 10+ days early'
           WHEN o.delay_days <= 0   THEN '2. 0-10 days early'
           WHEN o.delay_days <= 5   THEN '3. 1-5 days late'
           WHEN o.delay_days <= 15  THEN '4. 6-15 days late'
           ELSE                          '5. 15+ days late'
       END                                              AS delivery_timing,
       COUNT(*)                                         AS orders,
       ROUND(AVG(r.review_score), 2)                    AS avg_review,
       ROUND(100.0 * AVG(CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END), 1) AS bad_review_pct
FROM orders o
JOIN reviews r ON r.order_id = o.order_id
WHERE o.order_status = 'delivered' AND o.delay_days IS NOT NULL
GROUP BY 1
ORDER BY 1;


-- name: q5_repeat_customers
-- Q5. How many customers come back, and how much do they spend?
WITH per_customer AS (
    SELECT c.customer_unique_id,
           COUNT(DISTINCT o.order_id) AS orders,
           SUM(i.price)               AS spend
    FROM orders o
    JOIN customers   c ON c.customer_id = o.customer_id
    JOIN order_items i ON i.order_id    = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT CASE WHEN orders = 1 THEN 'one-time' ELSE 'repeat' END AS customer_type,
       COUNT(*)                                               AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)     AS customer_share_pct,
       ROUND(SUM(spend), 2)                                   AS revenue,
       ROUND(100.0 * SUM(spend) / SUM(SUM(spend)) OVER (), 1) AS revenue_share_pct,
       ROUND(AVG(spend), 2)                                   AS avg_spend_per_customer
FROM per_customer
GROUP BY 1;


-- name: q6_payment_methods
-- Q6. How do customers pay, and do they use installments?
SELECT payment_type,
       COUNT(DISTINCT order_id)                                   AS orders,
       ROUND(100.0 * COUNT(DISTINCT order_id)
             / (SELECT COUNT(DISTINCT order_id) FROM payments), 1) AS order_share_pct,
       ROUND(SUM(payment_value), 2)                               AS total_paid,
       ROUND(AVG(payment_value), 2)                               AS avg_payment,
       ROUND(AVG(payment_installments), 1)                        AS avg_installments
FROM payments
GROUP BY payment_type
ORDER BY orders DESC;


-- name: q7_top_sellers
-- Q7. Who are the top 10 sellers, and are their customers happy?
SELECT i.seller_id,
       s.seller_city,
       s.seller_state,
       COUNT(DISTINCT i.order_id)      AS orders,
       ROUND(SUM(i.price), 2)          AS revenue,
       ROUND(AVG(r.review_score), 2)   AS avg_review,
       ROUND(100.0 * AVG(o.is_late), 1) AS late_pct
FROM order_items i
JOIN orders  o ON o.order_id  = i.order_id
JOIN sellers s ON s.seller_id = i.seller_id
LEFT JOIN reviews r ON r.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY i.seller_id, s.seller_city, s.seller_state
ORDER BY revenue DESC
LIMIT 10;


-- name: q8_category_late_rate
-- Q8. Which big categories (500+ orders) have the most late deliveries and lowest reviews?
WITH order_category AS (            -- one row per order and category
    SELECT DISTINCT o.order_id, p.category, o.is_late, o.delivery_days
    FROM orders o
    JOIN order_items i ON i.order_id   = o.order_id
    JOIN products    p ON p.product_id = i.product_id
    WHERE o.order_status = 'delivered'
)
SELECT oc.category,
       COUNT(*)                            AS orders,
       ROUND(100.0 * AVG(oc.is_late), 1)   AS late_pct,
       ROUND(AVG(oc.delivery_days), 1)     AS avg_delivery_days,
       ROUND(AVG(r.review_score), 2)       AS avg_review
FROM order_category oc
LEFT JOIN reviews r ON r.order_id = oc.order_id
GROUP BY oc.category
HAVING COUNT(*) >= 500
ORDER BY late_pct DESC
LIMIT 10;
