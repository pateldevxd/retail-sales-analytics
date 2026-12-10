# Power BI dashboard - build guide

About 30-45 minutes in **Power BI Desktop** (free, Windows).
When it's done, save it as `dashboard/olist_sales_dashboard.pbix` and put screenshots of each page in `dashboard/screenshots/`.

## 1. Get the data

1. Run `python src/build_dashboard_data.py` (creates `dashboard/data/`).
2. Power BI: **Home > Get data > Text/CSV** and load all 6 files from `dashboard/data/`:
   `fact_sales`, `fact_forecast`, `dim_date`, `dim_category`, `dim_customer`, `dim_seller`.
   (Already on BigQuery? Use **Get data > Google BigQuery** and the `v_dashboard_daily` view instead.)
3. In **Transform data** (Power Query) check the types: `order_date`, `date`, `forecast_week` = Date; `price`, `freight_value`, `forecast`, `actual` = Decimal; `is_late`, `review_score` = Whole number.

## 2. Model (star schema)

Model view > drag to create these relationships (all **many-to-one, single direction**):

| From (many) | To (one) |
|---|---|
| `fact_sales[order_date]` | `dim_date[date]` |
| `fact_sales[category]` | `dim_category[category]` |
| `fact_sales[customer_unique_id]` | `dim_customer[customer_unique_id]` |
| `fact_sales[seller_id]` | `dim_seller[seller_id]` |
| `fact_forecast[category]` | `dim_category[category]` |

Then:
- Select `dim_date` > **Table tools > Mark as date table** > `date`.
- `dim_date[month]`: **Sort by column** > `month_number`. `dim_date[weekday]`: sort by `weekday_number`.
- Hide the ID columns in the fact tables (right-click > Hide in report view).
- **View > Themes > Browse for themes** > `dashboard/olist_theme.json`.

## 3. Measures

Create an empty table `_Measures` (Home > Enter data > Load). Add every measure from [`measures.dax`](measures.dax) with **Modeling > New measure**, plus the `Delivery Timing` calculated column on `fact_sales`.
Format: revenue measures as currency (R$), `%` measures as percentage with 1 decimal.

## 4. Pages

Put the same **slicers** at the top of pages 1-3: date range (`dim_date[date]`, "Between"), `dim_category[category_group]`, `dim_customer[state]`. Use **View > Sync slicers** so they apply across pages.

### Page 1 - Executive overview
| Visual | Fields |
|---|---|
| 5 KPI cards | `Total Revenue`, `Orders`, `Avg Order Value`, `Avg Review`, `Late Delivery %` |
| Line chart | X: `dim_date[year_month]`, Y: `Total Revenue`, tooltip: `Revenue MoM %` |
| Bar chart (horizontal) | Y: `dim_category[category_name]`, X: `Total Revenue`, Top N filter = 10 |
| Filled map | Location: `dim_customer[state]` (set Data category = State or Province, add ", Brazil"), color: `Total Revenue` |

### Page 2 - Delivery & satisfaction
| Visual | Fields |
|---|---|
| 3 KPI cards | `Avg Delivery Days`, `Late Delivery %`, `Bad Review %` |
| Column chart | X: `fact_sales[Delivery Timing]`, Y: `Avg Review` (the key chart: reviews fall from ~4.3 to ~1.7 when late) |
| Bar chart | Y: `dim_customer[state]`, X: `Avg Delivery Days`, sorted descending |
| Scatter | Details: `dim_category[category_name]`, X: `Late Delivery %`, Y: `Avg Review`, size: `Orders` |

### Page 3 - Customers
| Visual | Fields |
|---|---|
| 3 KPI cards | `Customers`, `Repeat Customer %`, `Revenue per Customer` |
| Bar chart | Y: `dim_customer[segment]`, X: count of `customer_unique_id` (from `dim_customer`) |
| Matrix heatmap | Rows: `dim_date[weekday]`, Columns: `fact_sales[order_hour]`, Values: `Orders`, conditional formatting > background color (white to blue) |
| Bar chart | Y: `fact_sales[payment_type]`, X: `Orders` |

### Page 4 - Forecast (Step 7 model)
| Visual | Fields |
|---|---|
| 2 KPI cards | `Forecast Error %`, `Baseline Error %` |
| Line chart | X: `fact_forecast[forecast_week]`, Y: `Actual Revenue (Test)`, `Forecast Revenue`, `Baseline Revenue` |
| Table | `dim_category[category_name]`, `Actual Revenue (Test)`, `Forecast Revenue`, `Forecast Error %`, `Baseline Error %` |
| Slicer | `dim_category[category_name]` (dropdown) |

## 5. Finish

- Title each page (text box) and add a one-line takeaway under the title, for example *"Late deliveries cut review scores by more than half"*.
- Check numbers against the project: all-time revenue (price, excluding canceled/unavailable orders) should be about **R$ 13.49M**, and orders about **98,200**.
- Save, then **Export > PDF** for a quick shareable version, and take screenshots for the README.
