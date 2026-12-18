-- Q6  Does late delivery hurt customer satisfaction?  Review score by delivery-vs-promise bucket
-- Skills: CASE bucketing, conditional aggregation, ordered output
SELECT CASE WHEN delay_days <= -7 THEN '1. 7+ days early'
            WHEN delay_days <= 0  THEN '2. 0-7 days early'
            WHEN delay_days <= 3  THEN '3. 1-3 days late'
            WHEN delay_days <= 7  THEN '4. 4-7 days late'
            ELSE                       '5. 7+ days late' END           AS delivery_vs_promise,
       COUNT(*)                                                       AS orders,
       ROUND(AVG(review_score), 2)                                    AS avg_review,
       ROUND(100.0 * SUM(review_score <= 2) / COUNT(*), 1)            AS pct_1_2_star,
       ROUND(100.0 * SUM(review_score = 5) / COUNT(*), 1)             AS pct_5_star
FROM orders_enriched
WHERE order_status = 'delivered' AND delay_days IS NOT NULL AND review_score IS NOT NULL
GROUP BY 1
ORDER BY 1;
