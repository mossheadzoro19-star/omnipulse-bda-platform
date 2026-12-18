-- Q1  Monthly revenue trend with month-over-month growth and a 3-month moving average
-- Skills: CTE, date functions, window functions (LAG, AVG OVER ROWS)
WITH monthly AS (
    SELECT strftime('%Y-%m', order_purchase_timestamp) AS month,
           COUNT(*)                                     AS orders,
           ROUND(SUM(items_value), 2)                   AS revenue,
           ROUND(AVG(items_value), 2)                   AS avg_order_value
    FROM orders_enriched
    WHERE order_status = 'delivered'
    GROUP BY 1
)
SELECT month, orders, revenue, avg_order_value,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month)) / LAG(revenue) OVER (ORDER BY month), 1) AS mom_growth_pct,
       ROUND(AVG(revenue) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2)            AS revenue_3m_avg
FROM monthly
WHERE month >= '2017-01' AND month <= '2018-08'   -- full months only (data is sparse outside this window)
ORDER BY month;
