-- ====================================================================
-- 03: Monthly Cohort Retention Matrix
-- Technique: Recursive/Chained CTEs, STRFTIME, Window Functions
-- Business Goal: Measure MoM Customer Retention Curves across 24 Months
-- ====================================================================

WITH customer_first_order AS (
    -- Identify the acquisition cohort (month of first purchase) for each customer
    SELECT 
        o.customer_key,
        MIN(d.calendar_date) AS first_order_date,
        STRFTIME('%Y-%m', MIN(d.calendar_date)) AS cohort_month
    FROM fact_orders o
    JOIN dim_date d ON o.order_date_key = d.date_key
    WHERE o.order_status = 'Completed'
    GROUP BY o.customer_key
),
customer_activities AS (
    -- Map all subsequent purchases to activity months
    SELECT 
        o.customer_key,
        cfo.cohort_month,
        STRFTIME('%Y-%m', d.calendar_date) AS activity_month,
        -- Calculate the period index (0 = cohort month, 1 = month + 1, etc.)
        (
            (CAST(STRFTIME('%Y', d.calendar_date) AS INTEGER) - CAST(SUBSTR(cfo.cohort_month, 1, 4) AS INTEGER)) * 12 +
            (CAST(STRFTIME('%m', d.calendar_date) AS INTEGER) - CAST(SUBSTR(cfo.cohort_month, 6, 2) AS INTEGER))
        ) AS month_number
    FROM fact_orders o
    JOIN dim_date d ON o.order_date_key = d.date_key
    JOIN customer_first_order cfo ON o.customer_key = cfo.customer_key
    WHERE o.order_status = 'Completed'
    GROUP BY o.customer_key, cfo.cohort_month, STRFTIME('%Y-%m', d.calendar_date), month_number
),
cohort_sizes AS (
    -- Denominator: Base count of distinct customers acquired in each cohort
    SELECT 
        cohort_month,
        COUNT(DISTINCT customer_key) AS initial_cohort_size
    FROM customer_first_order
    GROUP BY cohort_month
),
retention_counts AS (
    -- Active customers returning in month_number
    SELECT 
        ca.cohort_month,
        ca.month_number,
        COUNT(DISTINCT ca.customer_key) AS active_customers
    FROM customer_activities ca
    GROUP BY ca.cohort_month, ca.month_number
)
-- Output Cohort Retention Table
SELECT 
    rc.cohort_month,
    cs.initial_cohort_size,
    rc.month_number,
    rc.active_customers,
    ROUND((rc.active_customers * 100.0 / cs.initial_cohort_size), 2) AS retention_rate_pct
FROM retention_counts rc
JOIN cohort_sizes cs ON rc.cohort_month = cs.cohort_month
WHERE rc.month_number <= 12 -- Track retention through Month 12
ORDER BY rc.cohort_month ASC, rc.month_number ASC;
