-- Each check returns the number of rows that break a rule. 0 = pass.
TRUNCATE ops.data_quality_checks;

INSERT INTO ops.data_quality_checks(check_name, table_name, failed_rows, passed)
SELECT 'order_id is unique', 'mart.fact_orders', COUNT(*) - COUNT(DISTINCT order_id), COUNT(*) = COUNT(DISTINCT order_id)
FROM mart.fact_orders;

INSERT INTO ops.data_quality_checks
SELECT 'every order item points to an existing order', 'mart.fact_order_items', COUNT(*), COUNT(*) = 0, now()
FROM mart.fact_order_items i LEFT JOIN mart.fact_orders o USING (order_id) WHERE o.order_id IS NULL;

INSERT INTO ops.data_quality_checks
SELECT 'order-level item value equals sum of item rows (no fan-out)', 'mart.fact_orders', COUNT(*), COUNT(*) = 0, now()
FROM (SELECT o.order_id FROM mart.fact_orders o
      JOIN (SELECT order_id, SUM(price) s FROM mart.fact_order_items GROUP BY 1) i USING (order_id)
      WHERE ABS(o.items_value - i.s) > 0.01) x;

INSERT INTO ops.data_quality_checks
SELECT 'delivered orders have a delivery date', 'mart.fact_orders', COUNT(*), COUNT(*) <= 10, now()
FROM mart.fact_orders WHERE order_status = 'delivered' AND delivered_ts IS NULL;

INSERT INTO ops.data_quality_checks
SELECT 'delivery date is not before purchase date', 'mart.fact_deliveries', COUNT(*), COUNT(*) = 0, now()
FROM mart.fact_deliveries WHERE delivered_ts < purchase_ts;

INSERT INTO ops.data_quality_checks
SELECT 'price and freight are not negative', 'mart.fact_order_items', COUNT(*), COUNT(*) = 0, now()
FROM mart.fact_order_items WHERE price < 0 OR freight_value < 0;

INSERT INTO ops.data_quality_checks
SELECT 'review score between 1 and 5', 'mart.fact_reviews', COUNT(*), COUNT(*) = 0, now()
FROM mart.fact_reviews WHERE review_score NOT BETWEEN 1 AND 5;

INSERT INTO ops.data_quality_checks
SELECT 'customer has a known region', 'mart.dim_customer', COUNT(*), COUNT(*) = 0, now()
FROM mart.dim_customer WHERE region IS NULL;

INSERT INTO ops.data_quality_checks
SELECT 'products with missing weight', 'mart.dim_product', COUNT(*), COUNT(*) < 10, now()
FROM mart.dim_product WHERE weight_g IS NULL;
