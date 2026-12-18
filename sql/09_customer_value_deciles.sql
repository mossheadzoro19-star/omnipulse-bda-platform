-- Q9  Customer value concentration: revenue share of each spend decile
-- Skills: CTE, NTILE, window share
WITH spend AS (
    SELECT customer_unique_id, SUM(items_value) AS spend
    FROM orders_enriched
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
ranked AS (
    SELECT spend, NTILE(10) OVER (ORDER BY spend DESC) AS decile FROM spend
)
SELECT decile,
       COUNT(*)                                              AS customers,
       ROUND(MIN(spend), 2)                                  AS min_spend,
       ROUND(SUM(spend), 2)                                  AS revenue,
       ROUND(100.0 * SUM(spend) / SUM(SUM(spend)) OVER (), 1) AS pct_of_revenue
FROM ranked
GROUP BY decile
ORDER BY decile;
