-- Q2  Category revenue ranking with cumulative share (Pareto / 80-20 view)
-- Skills: multi-table JOIN, RANK, running SUM window
WITH cat AS (
    SELECT p.category,
           COUNT(DISTINCT oi.order_id)  AS orders,
           COUNT(*)                     AS units,
           ROUND(SUM(oi.price), 2)      AS revenue,
           ROUND(AVG(oi.price), 2)      AS avg_price
    FROM order_items oi
    JOIN orders   o ON o.order_id   = oi.order_id AND o.order_status = 'delivered'
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY p.category
)
SELECT RANK() OVER (ORDER BY revenue DESC)                                        AS revenue_rank,
       category, orders, units, revenue, avg_price,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2)                           AS revenue_share_pct,
       ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC) / SUM(revenue) OVER (), 2) AS cumulative_share_pct
FROM cat
ORDER BY revenue_rank;
