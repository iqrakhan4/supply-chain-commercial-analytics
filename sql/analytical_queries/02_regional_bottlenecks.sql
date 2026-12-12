-- Customer states ranked by late rate (min 300 deliveries), with freight share of order value
WITH state_stats AS (
    SELECT d.customer_state, d.customer_region,
           COUNT(*)                                     AS deliveries,
           AVG(d.is_late::int)                          AS late_rate,
           AVG(d.delivery_days)                         AS avg_delivery_days,
           SUM(f.freight_value) / NULLIF(SUM(f.items_value), 0) AS freight_to_value
    FROM mart.fact_deliveries d JOIN mart.fact_orders f USING (order_id)
    GROUP BY 1, 2
)
SELECT customer_state, customer_region, deliveries,
       ROUND(late_rate::numeric, 4)          AS late_rate,
       ROUND(avg_delivery_days::numeric, 1)  AS avg_delivery_days,
       ROUND(freight_to_value::numeric, 3)   AS freight_to_value,
       RANK() OVER (ORDER BY late_rate DESC) AS late_rank
FROM state_stats WHERE deliveries >= 300
ORDER BY late_rank;
