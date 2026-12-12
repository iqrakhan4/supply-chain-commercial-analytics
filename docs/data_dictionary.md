# Data dictionary (key fields)

| Field | Table | Meaning | Notes |
|---|---|---|---|
| order_id | all facts | Order identifier | 99,441 orders |
| customer_id | fact_orders | Customer id **per order** | A repeat buyer gets a new one each order |
| customer_unique_id | dim_customer | The actual person | Use for repeat and RFM analysis |
| purchase_ts | fact_orders | When the order was placed | Used for monthly and weekly reporting |
| estimated_ts | fact_orders | Delivery date promised to the customer | |
| delivered_ts | fact_orders | Actual delivery to customer | |
| is_late | fact_deliveries | delivered date > promised date | 6.8% of delivered orders |
| delivery_days / promised_days | fact_deliveries | Days from purchase to delivery / to promised date | |
| distance_km | fact_deliveries | Seller → customer straight-line distance | Haversine on median postcode coordinates |
| items_value / freight_value | fact_orders | Sum of item prices / freight for the order | BRL |
| paid_value | fact_orders | Sum of payments | BRL |
| review_score | fact_reviews | 1–5 stars | Latest review per order |
| origin | fact_marketing_leads | Channel the lead came from | organic_search, paid_search, social, ... |
| is_won | fact_marketing_leads | Lead became a signed seller | 842 of 8,000 |
| region | dim_geography | Brazil macro-region | North, Northeast, Central-West, Southeast, South |

## Analysis bands (built in `src/analytics/delivery_drivers.py`)
| Band | Cut points |
|---|---|
| distance_band | <100, 100–500, 500–1,000, 1,000–2,000, 2,000+ km |
| promise_band | <10, 10–20, 20–30, 30–40, 40+ promised days |
| weight_band | <0.5, 0.5–2, 2–10, 10+ kg (main product) |
| seller_volume_band | <30, 30–100, 100–500, 500+ delivered orders |
