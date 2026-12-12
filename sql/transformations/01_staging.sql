-- Staging: cast types, trim text, remove exact duplicates. One table per source file.

DROP TABLE IF EXISTS staging.orders CASCADE;
CREATE TABLE staging.orders AS
SELECT DISTINCT
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp::timestamp       AS purchase_ts,
    order_approved_at::timestamp              AS approved_ts,
    order_delivered_carrier_date::timestamp   AS carrier_ts,
    order_delivered_customer_date::timestamp  AS delivered_ts,
    order_estimated_delivery_date::timestamp  AS estimated_ts
FROM raw.orders;

DROP TABLE IF EXISTS staging.order_items CASCADE;
CREATE TABLE staging.order_items AS
SELECT order_id,
       order_item_id::int            AS order_item_id,
       product_id,
       seller_id,
       shipping_limit_date::timestamp AS shipping_limit_ts,
       price::numeric(12, 2)         AS price,
       freight_value::numeric(12, 2) AS freight_value
FROM raw.order_items;

DROP TABLE IF EXISTS staging.order_payments CASCADE;
CREATE TABLE staging.order_payments AS
SELECT order_id,
       payment_sequential::int        AS payment_sequential,
       payment_type,
       payment_installments::int      AS payment_installments,
       payment_value::numeric(12, 2)  AS payment_value
FROM raw.order_payments;

-- Some orders have more than one review: keep the latest one per order
DROP TABLE IF EXISTS staging.order_reviews CASCADE;
CREATE TABLE staging.order_reviews AS
SELECT DISTINCT ON (order_id)
       review_id, order_id,
       review_score::int                    AS review_score,
       review_comment_message IS NOT NULL   AS has_comment,
       review_creation_date::timestamp      AS review_created_ts
FROM raw.order_reviews
ORDER BY order_id, review_answer_timestamp::timestamp DESC;

DROP TABLE IF EXISTS staging.customers CASCADE;
CREATE TABLE staging.customers AS
SELECT customer_id, customer_unique_id,
       LPAD(customer_zip_code_prefix, 5, '0') AS zip_prefix,
       INITCAP(TRIM(customer_city))           AS city,
       UPPER(TRIM(customer_state))            AS state
FROM raw.customers;

DROP TABLE IF EXISTS staging.sellers CASCADE;
CREATE TABLE staging.sellers AS
SELECT seller_id,
       LPAD(seller_zip_code_prefix, 5, '0') AS zip_prefix,
       INITCAP(TRIM(seller_city))           AS city,
       UPPER(TRIM(seller_state))            AS state
FROM raw.sellers;

DROP TABLE IF EXISTS staging.products CASCADE;
CREATE TABLE staging.products AS
SELECT p.product_id,
       COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
       p.product_photos_qty::int     AS photos_qty,
       p.product_weight_g::numeric   AS weight_g,
       p.product_length_cm::numeric  AS length_cm,
       p.product_height_cm::numeric  AS height_cm,
       p.product_width_cm::numeric   AS width_cm
FROM raw.products p
LEFT JOIN raw.category_translation t USING (product_category_name);

-- ~1M geolocation rows, many per postcode: keep one median point per postcode prefix
DROP TABLE IF EXISTS staging.geolocation CASCADE;
CREATE TABLE staging.geolocation AS
SELECT LPAD(geolocation_zip_code_prefix, 5, '0') AS zip_prefix,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY geolocation_lat::float) AS lat,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY geolocation_lng::float) AS lng,
       COUNT(*) AS points
FROM raw.geolocation
-- drop points outside Brazil's bounding box (known bad coordinates in the source)
WHERE geolocation_lat::float BETWEEN -34 AND 6
  AND geolocation_lng::float BETWEEN -74 AND -34
GROUP BY 1;

DROP TABLE IF EXISTS staging.marketing_leads CASCADE;
CREATE TABLE staging.marketing_leads AS
SELECT m.mql_id,
       m.first_contact_date::date      AS first_contact_date,
       m.landing_page_id,
       COALESCE(m.origin, 'unknown')   AS origin,
       d.seller_id,
       d.won_date::timestamp           AS won_ts,
       d.business_segment,
       d.lead_type,
       d.business_type,
       d.declared_monthly_revenue::numeric AS declared_monthly_revenue
FROM raw.marketing_qualified_leads m
LEFT JOIN raw.closed_deals d USING (mql_id);
