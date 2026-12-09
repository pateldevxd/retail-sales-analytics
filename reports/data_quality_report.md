# Data Quality Report

## Raw tables

| Table | Rows | Columns | Duplicate rows | Cells missing |
|---|---|---|---|---|
| customers | 99,441 | 5 | 0 | 0 |
| orders | 99,441 | 8 | 0 | 4,908 |
| order_items | 112,650 | 7 | 0 | 0 |
| payments | 103,886 | 5 | 0 | 0 |
| reviews | 100,000 | 7 | 0 | 146,532 |
| products | 32,951 | 9 | 0 | 2,448 |
| sellers | 3,095 | 4 | 0 | 0 |
| category_translation | 71 | 2 | 0 | 0 |

## Missing values by column

- **orders.order_approved_at**: 160 missing (0.2%)
- **orders.order_delivered_carrier_date**: 1,783 missing (1.8%)
- **orders.order_delivered_customer_date**: 2,965 missing (3.0%)
- **reviews.review_comment_title**: 88,285 missing (88.3%)
- **reviews.review_comment_message**: 58,247 missing (58.2%)
- **products.product_category_name**: 610 missing (1.9%)
- **products.product_name_lenght**: 610 missing (1.9%)
- **products.product_description_lenght**: 610 missing (1.9%)
- **products.product_photos_qty**: 610 missing (1.9%)
- **products.product_weight_g**: 2 missing (0.0%)
- **products.product_length_cm**: 2 missing (0.0%)
- **products.product_height_cm**: 2 missing (0.0%)
- **products.product_width_cm**: 2 missing (0.0%)

## Cleaning steps

- orders: parsed 5 date columns; added delivery_days, delay_days, is_late, purchase_month (0 orders have a delivery date before the purchase date)
- products: fixed 'lenght' column typos, translated categories to English, 610 products labelled 'unknown', filled size/weight gaps with medians
- order_items: parsed shipping_limit_date, added item_total = price + freight_value
- payments: removed 3 rows with payment_type 'not_defined'
- reviews: removed line breaks inside comments, kept the latest review per order (removed 559 extra reviews)
- customers, sellers: city names converted to Title Case

## Output

- **sales_master.csv**: 112,650 rows x 31 columns (one row per order item)

## First look

- Period: 04 Sep 2016 to 17 Oct 2018
- Orders: 99,441 | Customers: 96,096 | Sellers: 3,095
- Revenue from delivered orders (price + freight): R$ 15,419,774
- Average delivery time: 12.6 days | Late deliveries: 8.1% of delivered orders
- Average review score: 4.07 / 5
- Top 5 categories by revenue: health_beauty (R$ 1,233,132), watches_gifts (R$ 1,166,177), bed_bath_table (R$ 1,023,435), sports_leisure (R$ 954,853), computers_accessories (R$ 888,725)