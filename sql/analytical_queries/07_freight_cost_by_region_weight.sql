-- Freight burden by customer region and product weight band: what shipping really costs per order
WITH o AS (
    SELECT f.customer_region,
           CASE WHEN p.weight_g < 500 THEN '1. <0.5 kg' WHEN p.weight_g < 2000 THEN '2. 0.5-2 kg'
                WHEN p.weight_g < 10000 THEN '3. 2-10 kg' ELSE '4. 10+ kg' END AS weight_band,
           f.freight_value, f.items_value
    FROM mart.fact_orders f
    JOIN mart.dim_product p ON p.product_id = f.main_product_id
    WHERE f.order_status = 'delivered' AND f.items_value > 0 AND p.weight_g IS NOT NULL
)
SELECT customer_region, weight_band, COUNT(*) AS orders,
       ROUND(AVG(freight_value), 2)                                  AS avg_freight,
       ROUND(SUM(freight_value) / SUM(items_value), 3)               AS freight_to_value,
       ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY freight_value)::numeric, 2) AS median_freight
FROM o
GROUP BY 1, 2
HAVING COUNT(*) >= 50
ORDER BY 1, 2;
