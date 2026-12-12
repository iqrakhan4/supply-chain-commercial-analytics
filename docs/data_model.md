# Data model (mart schema)

| Table | Grain (one row per…) | Rows | Key columns |
|---|---|---|---|
| dim_customer | order-level customer id | 99,441 | customer_id, customer_unique_id (the real person), state, region, lat/lng |
| dim_seller | seller | 3,095 | seller_id, state, region, acquisition_channel |
| dim_product | product | 32,951 | product_id, category (English), weight_g, volume_cm3 |
| dim_geography | Brazilian state | 27 | state, region (5 macro-regions) |
| dim_date | calendar day | 1,096 | date_key, week_start, year_month |
| fact_orders | order | 99,441 | items_value, freight_value, paid_value, review_score, customer_region |
| fact_order_items | order line | 112,650 | order_id, product_id, seller_id, price, freight_value |
| fact_payments | payment line | 103,886 | payment_type, installments, payment_value |
| fact_deliveries | delivered order | 96,470 | delivery_days, promised_days, is_late, distance_km |
| fact_reviews | order (latest review) | 99,441 | review_score, has_comment |
| fact_marketing_leads | marketing-qualified lead | 8,000 | origin (channel), is_won, seller_id |
| agg_route_performance | seller state → customer state lane (100+ deliveries) | 70 | deliveries, late_rate, avg_delivery_days, avg_distance_km, freight_to_value |

## Relationships for Power BI / Tableau
```
dim_customer 1─* fact_orders *─1 dim_date (purchase_date)
fact_orders 1─* fact_order_items *─1 dim_product
fact_order_items *─1 dim_seller
fact_orders 1─1 fact_deliveries, 1─1 fact_reviews, 1─* fact_payments
dim_geography 1─* dim_customer (state)
```

## The double-counting trap
An order with 3 items and 2 payments joined directly gives 6 rows, so `SUM(price)` triples and `SUM(payment)` doubles.
`fact_orders` aggregates items and payments in separate CTEs first. Quality check
"order-level item value equals sum of item rows" guards this on every run.
