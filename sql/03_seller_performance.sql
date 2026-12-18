-- Q3  Seller scorecard: revenue, review score and late-delivery rate, with quartile bands
-- Skills: CTEs, JOINs, conditional aggregation, NTILE
WITH seller_orders AS (
    SELECT oi.seller_id, oi.order_id, SUM(oi.price) AS revenue
    FROM order_items oi
    JOIN orders o ON o.order_id = oi.order_id AND o.order_status = 'delivered'
    GROUP BY oi.seller_id, oi.order_id
),
seller_stats AS (
    SELECT so.seller_id, s.seller_state,
           COUNT(*)                          AS orders,
           ROUND(SUM(so.revenue), 2)         AS revenue,
           ROUND(AVG(e.review_score), 2)     AS avg_review,
           ROUND(100.0 * AVG(e.is_late), 1)  AS late_rate_pct
    FROM seller_orders so
    JOIN sellers s          ON s.seller_id = so.seller_id
    JOIN orders_enriched e  ON e.order_id  = so.order_id
    GROUP BY so.seller_id, s.seller_state
    HAVING COUNT(*) >= 30                     -- ignore tiny sellers
)
SELECT seller_id, seller_state, orders, revenue, avg_review, late_rate_pct,
       NTILE(4) OVER (ORDER BY revenue DESC)  AS revenue_quartile,
       RANK()   OVER (ORDER BY revenue DESC)  AS revenue_rank
FROM seller_stats
ORDER BY revenue_rank
LIMIT 25;
