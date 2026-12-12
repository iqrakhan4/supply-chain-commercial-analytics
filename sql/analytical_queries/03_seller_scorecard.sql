-- Seller scorecard: volume, revenue, late rate, review score, and percentile rank within all sellers
WITH seller AS (
    SELECT oi.seller_id,
           COUNT(DISTINCT oi.order_id) AS orders,
           SUM(oi.price)               AS revenue,
           AVG(d.is_late::int)         AS late_rate,
           AVG(r.review_score)         AS avg_review
    FROM mart.fact_order_items oi
    LEFT JOIN mart.fact_deliveries d USING (order_id)
    LEFT JOIN mart.fact_reviews r USING (order_id)
    GROUP BY oi.seller_id
    HAVING COUNT(DISTINCT oi.order_id) >= 30
)
SELECT s.seller_id, ds.state AS seller_state, ds.acquisition_channel, s.orders,
       ROUND(s.revenue, 2)                          AS revenue,
       ROUND(s.late_rate::numeric, 4)               AS late_rate,
       ROUND(s.avg_review::numeric, 2)              AS avg_review,
       ROUND(PERCENT_RANK() OVER (ORDER BY s.revenue)::numeric, 3)     AS revenue_percentile,
       CASE WHEN s.late_rate > 0.15 AND s.avg_review < 3.8 THEN 'at risk'
            WHEN s.late_rate < 0.05 AND s.avg_review >= 4.3 THEN 'strong'
            ELSE 'watch' END                        AS seller_status
FROM seller s JOIN mart.dim_seller ds USING (seller_id)
ORDER BY s.revenue DESC;
