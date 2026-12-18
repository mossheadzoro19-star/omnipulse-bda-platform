-- Q10  Top 3 products inside each of the 10 biggest categories
-- Skills: ROW_NUMBER() OVER (PARTITION BY ...), CTE reuse, filtering on window results
WITH prod_rev AS (
    SELECT p.category, oi.product_id, COUNT(*) AS units, ROUND(SUM(oi.price), 2) AS revenue
    FROM order_items oi
    JOIN orders   o ON o.order_id   = oi.order_id AND o.order_status = 'delivered'
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY p.category, oi.product_id
),
cat_rank AS (
    SELECT category, SUM(revenue) AS cat_revenue, RANK() OVER (ORDER BY SUM(revenue) DESC) AS cat_rank
    FROM prod_rev GROUP BY category
),
ranked AS (
    SELECT pr.*, ROW_NUMBER() OVER (PARTITION BY pr.category ORDER BY pr.revenue DESC) AS rn
    FROM prod_rev pr
)
SELECT c.cat_rank, r.category, r.rn AS product_rank, r.product_id, r.units, r.revenue,
       ROUND(100.0 * r.revenue / c.cat_revenue, 1) AS pct_of_category
FROM ranked r
JOIN cat_rank c ON c.category = r.category
WHERE r.rn <= 3 AND c.cat_rank <= 10
ORDER BY c.cat_rank, r.rn;
