-- Star schema for reporting. Grain is written above every table.
-- Rule: items and payments are aggregated to order level SEPARATELY before joining,
-- otherwise an order with 3 items and 2 payments would be counted 6 times.

-- grain: one row per Brazilian state
DROP TABLE IF EXISTS mart.dim_geography CASCADE;
CREATE TABLE mart.dim_geography AS
SELECT * FROM (VALUES
 ('AC','North'),('AP','North'),('AM','North'),('PA','North'),('RO','North'),('RR','North'),('TO','North'),
 ('AL','Northeast'),('BA','Northeast'),('CE','Northeast'),('MA','Northeast'),('PB','Northeast'),
 ('PE','Northeast'),('PI','Northeast'),('RN','Northeast'),('SE','Northeast'),
 ('DF','Central-West'),('GO','Central-West'),('MT','Central-West'),('MS','Central-West'),
 ('ES','Southeast'),('MG','Southeast'),('RJ','Southeast'),('SP','Southeast'),
 ('PR','South'),('RS','South'),('SC','South')) AS t(state, region);

-- grain: one row per calendar day
DROP TABLE IF EXISTS mart.dim_date CASCADE;
CREATE TABLE mart.dim_date AS
SELECT d::date AS date_key,
       EXTRACT(year FROM d)::int    AS year,
       EXTRACT(month FROM d)::int   AS month,
       EXTRACT(isodow FROM d)::int  AS day_of_week,
       DATE_TRUNC('week', d)::date  AS week_start,
       TO_CHAR(d, 'YYYY-MM')        AS year_month
FROM GENERATE_SERIES('2016-01-01'::date, '2018-12-31'::date, '1 day') AS d;

-- grain: one row per order-placing customer id (customer_unique_id = the real person)
DROP TABLE IF EXISTS mart.dim_customer CASCADE;
CREATE TABLE mart.dim_customer AS
SELECT c.customer_id, c.customer_unique_id, c.zip_prefix, c.city, c.state, g.region, geo.lat, geo.lng
FROM staging.customers c
LEFT JOIN mart.dim_geography g USING (state)
LEFT JOIN staging.geolocation geo USING (zip_prefix);

-- grain: one row per seller
DROP TABLE IF EXISTS mart.dim_seller CASCADE;
CREATE TABLE mart.dim_seller AS
SELECT s.seller_id, s.zip_prefix, s.city, s.state, g.region, geo.lat, geo.lng,
       ml.origin AS acquisition_channel, ml.business_segment, ml.won_ts
FROM staging.sellers s
LEFT JOIN mart.dim_geography g USING (state)
LEFT JOIN staging.geolocation geo USING (zip_prefix)
LEFT JOIN staging.marketing_leads ml ON ml.seller_id = s.seller_id;

-- grain: one row per product
DROP TABLE IF EXISTS mart.dim_product CASCADE;
CREATE TABLE mart.dim_product AS
SELECT product_id, category, photos_qty, weight_g,
       length_cm * height_cm * width_cm AS volume_cm3
FROM staging.products;

-- grain: one row per order item
DROP TABLE IF EXISTS mart.fact_order_items CASCADE;
CREATE TABLE mart.fact_order_items AS
SELECT oi.*, o.purchase_ts::date AS purchase_date
FROM staging.order_items oi JOIN staging.orders o USING (order_id);

-- grain: one row per payment line
DROP TABLE IF EXISTS mart.fact_payments CASCADE;
CREATE TABLE mart.fact_payments AS SELECT * FROM staging.order_payments;

-- grain: one row per order
DROP TABLE IF EXISTS mart.fact_orders CASCADE;
CREATE TABLE mart.fact_orders AS
WITH items AS (
    SELECT order_id,
           COUNT(*)                     AS n_items,
           COUNT(DISTINCT seller_id)    AS n_sellers,
           SUM(price)                   AS items_value,
           SUM(freight_value)           AS freight_value,
           MIN(seller_id)               AS main_seller_id,
           MIN(product_id)              AS main_product_id
    FROM staging.order_items GROUP BY order_id
), pays AS (
    SELECT order_id, SUM(payment_value) AS paid_value,
           MAX(payment_installments) AS max_installments,
           MIN(payment_type) FILTER (WHERE payment_sequential = 1) AS main_payment_type
    FROM staging.order_payments GROUP BY order_id
)
SELECT o.order_id, o.customer_id, c.customer_unique_id, o.order_status,
       o.purchase_ts, o.purchase_ts::date AS purchase_date, o.approved_ts, o.carrier_ts, o.delivered_ts, o.estimated_ts,
       c.state AS customer_state, c.region AS customer_region,
       i.n_items, i.n_sellers, i.items_value, i.freight_value, i.main_seller_id, i.main_product_id,
       p.paid_value, p.max_installments, p.main_payment_type,
       r.review_score
FROM staging.orders o
LEFT JOIN mart.dim_customer c USING (customer_id)
LEFT JOIN items i USING (order_id)
LEFT JOIN pays  p USING (order_id)
LEFT JOIN staging.order_reviews r USING (order_id);

-- grain: one row per delivered order (delivery milestones and SLA outcome)
DROP TABLE IF EXISTS mart.fact_deliveries CASCADE;
CREATE TABLE mart.fact_deliveries AS
SELECT f.order_id, f.main_seller_id AS seller_id, s.state AS seller_state, f.customer_state, f.customer_region,
       f.purchase_ts, f.delivered_ts, f.estimated_ts,
       EXTRACT(EPOCH FROM f.delivered_ts - f.purchase_ts) / 86400.0                 AS delivery_days,
       EXTRACT(EPOCH FROM f.estimated_ts - f.purchase_ts) / 86400.0                 AS promised_days,
       (f.delivered_ts::date > f.estimated_ts::date)                                AS is_late,
       -- great-circle distance seller -> customer in km (haversine)
       2 * 6371 * ASIN(SQRT(
            POWER(SIN(RADIANS(c.lat - s.lat) / 2), 2) +
            COS(RADIANS(s.lat)) * COS(RADIANS(c.lat)) * POWER(SIN(RADIANS(c.lng - s.lng) / 2), 2))) AS distance_km
FROM mart.fact_orders f
JOIN mart.dim_customer c USING (customer_id)
LEFT JOIN mart.dim_seller s ON s.seller_id = f.main_seller_id
WHERE f.order_status = 'delivered' AND f.delivered_ts IS NOT NULL;

-- grain: one row per review
DROP TABLE IF EXISTS mart.fact_reviews CASCADE;
CREATE TABLE mart.fact_reviews AS SELECT * FROM staging.order_reviews;

-- grain: one row per marketing-qualified lead
DROP TABLE IF EXISTS mart.fact_marketing_leads CASCADE;
CREATE TABLE mart.fact_marketing_leads AS
SELECT *, (seller_id IS NOT NULL) AS is_won FROM staging.marketing_leads;

-- mart.agg_route_performance is written by src/analytics/delivery_drivers.py
