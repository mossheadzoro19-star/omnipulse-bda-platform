-- Q7  Payment method mix, average ticket and instalment behaviour
-- Skills: aggregation on joined tables, window share
SELECT payment_type,
       COUNT(*)                                                AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)      AS pct_orders,
       ROUND(SUM(payment_value), 2)                            AS payment_value,
       ROUND(AVG(payment_value), 2)                            AS avg_ticket,
       ROUND(AVG(installments), 1)                             AS avg_installments
FROM orders_enriched
WHERE order_status = 'delivered' AND payment_type IS NOT NULL
GROUP BY payment_type
ORDER BY orders DESC;
