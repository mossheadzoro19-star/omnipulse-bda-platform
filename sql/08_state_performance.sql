-- Q8  Regional performance: revenue, logistics and satisfaction by customer state
-- Skills: aggregation, ratios, RANK
SELECT customer_state,
       COUNT(*)                                          AS orders,
       ROUND(SUM(items_value), 2)                        AS revenue,
       ROUND(AVG(delivery_days), 1)                      AS avg_delivery_days,
       ROUND(100.0 * AVG(is_late), 1)                    AS late_rate_pct,
       ROUND(100.0 * SUM(freight_value) / SUM(items_value), 1) AS freight_pct_of_value,
       ROUND(AVG(review_score), 2)                       AS avg_review,
       RANK() OVER (ORDER BY SUM(items_value) DESC)      AS revenue_rank
FROM orders_enriched
WHERE order_status = 'delivered' AND delivery_days IS NOT NULL
GROUP BY customer_state
ORDER BY revenue_rank;
