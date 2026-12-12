-- Category revenue, freight burden and review score; share of total revenue via window SUM
WITH cat AS (
    SELECT p.category, COUNT(DISTINCT oi.order_id) AS orders, SUM(oi.price) AS revenue,
           SUM(oi.freight_value) AS freight, AVG(r.review_score) AS avg_review
    FROM mart.fact_order_items oi
    JOIN mart.dim_product p USING (product_id)
    LEFT JOIN mart.fact_reviews r USING (order_id)
    GROUP BY 1
)
SELECT category, orders, ROUND(revenue, 2) AS revenue,
       ROUND(100 * revenue / SUM(revenue) OVER (), 2)        AS revenue_share_pct,
       ROUND(freight / NULLIF(revenue, 0), 3)                AS freight_to_revenue,
       ROUND(avg_review::numeric, 2)                         AS avg_review
FROM cat ORDER BY revenue DESC;
