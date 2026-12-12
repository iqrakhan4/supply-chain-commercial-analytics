# Power BI build kit

Power BI files (.pbix) can only be made in Power BI Desktop (Windows, free). Everything else is ready here:
the warehouse tables, the relationships, the measures (`measures.dax`) and the page layout below. Build time: ~2–3 hours.

## 1. Connect
1. Run `python run_pipeline.py` so PostgreSQL has the `mart` tables.
2. Power BI Desktop → **Get data → PostgreSQL database** → Server `localhost`, Database `supplysense`, **Import** mode.
   (If asked for a driver, install the Npgsql driver from the Power BI docs.) User `postgres`, password `postgres`.
3. Select these `mart` tables: dim_customer, dim_seller, dim_product, dim_geography, dim_date, fact_orders,
   fact_order_items, fact_deliveries, fact_reviews, fact_payments, fact_marketing_leads, agg_route_performance.

## 2. Power Query clean-up
* `fact_orders[purchase_date]`, `fact_order_items[purchase_date]`: type **Date**.
* `fact_deliveries[is_late]`, `fact_marketing_leads[is_won]`: type **True/False**.
* Rename `dim_geography[region]` → `Region`.
* Add a column in `fact_deliveries`: `Delivery Band = if [delivery_days] <= 7 then "0-7" else if [delivery_days] <= 14 then "8-14" else if [delivery_days] <= 30 then "15-30" else "30+"`.

## 3. Model view (relationships)
| From (many) | To (one) |
|---|---|
| fact_orders[customer_id] | dim_customer[customer_id] |
| fact_orders[purchase_date] | dim_date[date_key] |
| fact_order_items[order_id] | fact_orders[order_id] |
| fact_order_items[product_id] | dim_product[product_id] |
| fact_order_items[seller_id] | dim_seller[seller_id] |
| fact_deliveries[order_id] | fact_orders[order_id] (1:1, single direction) |
| fact_reviews[order_id] | fact_orders[order_id] (1:1) |
| fact_payments[order_id] | fact_orders[order_id] |
| dim_customer[state] | dim_geography[state] |

Mark `dim_date` as the date table (Table tools → Mark as date table → `date_key`).

## 4. Measures
Create a blank table `_Measures`, then paste each line of `measures.dax` as a new measure. Format % measures as percentage.

## 5. Pages
| Page | Visuals |
|---|---|
| **Executive Operations** | KPI cards: Orders, Revenue, On-Time Rate, Avg Delivery Days, Cancel Rate · line: Orders and On-Time Rate 3M Rolling by month · map or filled map: Late Rate by state · slicers: year-month, region |
| **Logistics Performance** | bar: Late Rate by customer state (top 10) · matrix: seller state × customer region with Avg Delivery Days, conditional formatting · scatter: Freight % of Value vs Late Rate by category · **drill-through** page "State detail" filtered by state |
| **Delivery Drivers** | cards: Late Rate, Late Rate 2000km+, Far vs Near Late Ratio · column: Late Rate by distance band (add a Distance Band column in Power Query: <100, 100–500, 500–1,000, 1,000–2,000, 2,000+ km) · bar: Share of All Late by customer region · table: agg_route_performance sorted by late_rate, conditional formatting |
| **Demand Trends** | cards: Orders, Orders YoY %, Revenue YoY % · line: Orders and Orders 3M Avg by month · column: Orders MoM % · matrix: region × year with Orders and Orders YoY % |
| **Freight Cost** | cards: Freight, Freight % of Value · matrix: customer region × weight band with Freight % of Value (heat-map formatting) · scatter: Freight % of Value vs Late Rate by state |
| **Commercial Intelligence** | funnel: Leads → Closed Deals by origin · bar: Lead Conversion % by origin · table: seller scorecard (from `data/processed/seller_scorecard.csv` or a SQL query) |

## 6. Bookmarks and Row-Level Security
* Bookmarks: "All regions" and "Northeast focus" on the Logistics page; add two buttons to switch.
* RLS demo: Modeling → Manage roles → role `Southeast manager` with filter on `dim_geography`: `[Region] = "Southeast"`.
  Test with **View as → Southeast manager**, take a screenshot for the README.

## 7. Screenshots
Export each page (File → Export → PDF, or Windows snipping tool) into `dashboards/screenshots/` and add them to the README.
