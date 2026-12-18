-- Q5  Monthly acquisition cohorts and retention (share of a cohort that orders again N months later)
-- Skills: multiple CTEs, MIN() first-purchase cohort, self-join on customer, window denominators
WITH orders_m AS (
    SELECT customer_unique_id,
           CAST(strftime('%Y', order_purchase_timestamp) AS INT) * 12 + CAST(strftime('%m', order_purchase_timestamp) AS INT) AS m
    FROM orders_enriched
    WHERE order_status = 'delivered'
),
cohort AS (
    SELECT customer_unique_id, MIN(m) AS cohort_m FROM orders_m GROUP BY customer_unique_id
),
activity AS (
    SELECT c.cohort_m, om.m - c.cohort_m AS months_since, COUNT(DISTINCT om.customer_unique_id) AS active_customers
    FROM orders_m om
    JOIN cohort c ON c.customer_unique_id = om.customer_unique_id
    GROUP BY c.cohort_m, om.m - c.cohort_m
)
SELECT printf('%04d-%02d', (a.cohort_m - 1) / 12, (a.cohort_m - 1) % 12 + 1) AS cohort_month,
       a.months_since,
       a.active_customers,
       ROUND(100.0 * a.active_customers / FIRST_VALUE(a.active_customers) OVER (PARTITION BY a.cohort_m ORDER BY a.months_since), 2) AS retention_pct
FROM activity a
WHERE a.cohort_m BETWEEN (2017 * 12 + 1) AND (2018 * 12 + 3)     -- Jan-2017 .. Mar-2018 cohorts, >= 5 months of follow-up
  AND a.months_since BETWEEN 0 AND 6
ORDER BY cohort_month, months_since;
