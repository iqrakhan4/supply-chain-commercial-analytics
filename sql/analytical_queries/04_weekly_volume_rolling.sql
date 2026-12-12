-- Weekly orders and revenue with 4-week rolling average and week-over-week change (LAG)
WITH weekly AS (
    SELECT DATE_TRUNC('week', purchase_ts)::date AS week_start,
           COUNT(*) AS orders, SUM(paid_value) AS revenue
    FROM mart.fact_orders
    WHERE purchase_ts >= '2017-01-02' AND purchase_ts < '2018-08-20'
    GROUP BY 1
)
SELECT week_start, orders, ROUND(revenue, 2) AS revenue,
       ROUND(AVG(orders) OVER (ORDER BY week_start ROWS BETWEEN 3 PRECEDING AND CURRENT ROW), 1) AS orders_4w_avg,
       ROUND(100.0 * (orders - LAG(orders) OVER (ORDER BY week_start)) / NULLIF(LAG(orders) OVER (ORDER BY week_start), 0), 1) AS wow_change_pct
FROM weekly ORDER BY week_start;
