-- Marketing funnel: lead -> closed deal -> seller that actually sold, by acquisition channel.
-- Leads arrived Jun-2017..May-2018; only sellers with a won deal can appear in orders.
WITH sold AS (
    SELECT DISTINCT seller_id FROM mart.fact_order_items
)
SELECT ml.origin AS channel,
       COUNT(*)                                     AS leads,
       COUNT(*) FILTER (WHERE ml.is_won)            AS closed_deals,
       COUNT(s.seller_id)                           AS sellers_with_sales,
       ROUND(100.0 * COUNT(*) FILTER (WHERE ml.is_won) / COUNT(*), 2) AS lead_to_deal_pct,
       ROUND(100.0 * COUNT(s.seller_id) / NULLIF(COUNT(*) FILTER (WHERE ml.is_won), 0), 2) AS deal_to_active_pct
FROM mart.fact_marketing_leads ml
LEFT JOIN sold s ON s.seller_id = ml.seller_id
GROUP BY 1 ORDER BY leads DESC;
