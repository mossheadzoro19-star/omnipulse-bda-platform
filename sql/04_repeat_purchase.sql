-- Q4  How many real customers come back?  (customer_unique_id, not customer_id)
-- Skills: nested aggregation, CASE bucketing, window share
WITH per_customer AS (
    SELECT customer_unique_id, COUNT(*) AS n_orders, SUM(items_value) AS spend
    FROM orders_enriched
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
)
SELECT CASE WHEN n_orders >= 4 THEN '4+' ELSE CAST(n_orders AS TEXT) END AS orders_placed,
       COUNT(*)                                                         AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)               AS pct_of_customers,
       ROUND(SUM(spend), 2)                                             AS revenue,
       ROUND(100.0 * SUM(spend) / SUM(SUM(spend)) OVER (), 2)           AS pct_of_revenue
FROM per_customer
GROUP BY 1
ORDER BY 1;
