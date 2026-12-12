-- Monthly delivery KPIs with a 3-month rolling on-time rate (window function)
WITH monthly AS (
    SELECT DATE_TRUNC('month', purchase_ts)::date AS month,
           COUNT(*)                                AS delivered_orders,
           AVG((NOT is_late)::int)                 AS on_time_rate,
           AVG(delivery_days)                      AS avg_delivery_days,
           PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY delivery_days) AS p90_delivery_days
    FROM mart.fact_deliveries
    WHERE purchase_ts >= '2017-01-01' AND purchase_ts < '2018-09-01'
    GROUP BY 1
)
SELECT month, delivered_orders,
       ROUND(on_time_rate::numeric, 4)      AS on_time_rate,
       ROUND(avg_delivery_days::numeric, 1) AS avg_delivery_days,
       ROUND(p90_delivery_days::numeric, 1) AS p90_delivery_days,
       ROUND(AVG(on_time_rate) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)::numeric, 4) AS on_time_rate_3m_rolling
FROM monthly ORDER BY month;
