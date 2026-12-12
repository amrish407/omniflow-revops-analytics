-- ====================================================================
-- 02: Advanced RFM Customer Segmentation & Behavioral Scoring
-- Technique: Multi-level CTEs, Window Functions (NTILE), Case Classification
-- Business Goal: Segment 1,600+ customers into actionable CRM tiers
-- ====================================================================

WITH customer_rfm_base AS (
    SELECT 
        c.customer_key,
        c.customer_id,
        c.customer_name,
        c.customer_tier,
        c.region,
        c.acquisition_channel,
        -- Recency: Days between latest snapshot date and customer's last order
        CAST(JULIANDAY((SELECT MAX(order_timestamp) FROM fact_orders)) - JULIANDAY(MAX(o.order_timestamp)) AS INTEGER) AS recency_days,
        -- Frequency: Total distinct completed orders
        COUNT(DISTINCT o.order_key) AS frequency,
        -- Monetary: Total gross spend (excluding refunded orders)
        ROUND(SUM(CASE WHEN o.order_status = 'Completed' THEN o.total_gross_amount ELSE 0 END), 2) AS monetary_value
    FROM dim_customer c
    INNER JOIN fact_orders o ON c.customer_key = o.customer_key
    WHERE o.order_status != 'Cancelled'
    GROUP BY c.customer_key, c.customer_id, c.customer_name, c.customer_tier, c.region, c.acquisition_channel
),
rfm_scores AS (
    SELECT 
        *,
        -- R Score: 5 is best (most recent, smallest recency_days)
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        -- F Score: 5 is best (highest frequency)
        NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
        -- M Score: 5 is best (highest monetary spend)
        NTILE(5) OVER (ORDER BY monetary_value ASC) AS m_score
    FROM customer_rfm_base
),
rfm_segmented AS (
    SELECT 
        *,
        (r_score * 100 + f_score * 10 + m_score) AS rfm_combined,
        CASE 
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN f_score >= 4 AND m_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score BETWEEN 2 AND 3 THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1 THEN 'Recent New Customers'
            WHEN r_score BETWEEN 2 AND 3 AND f_score BETWEEN 3 AND 5 THEN 'Need Attention'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk High-Value'
            WHEN r_score = 1 AND f_score BETWEEN 1 AND 2 THEN 'Hibernating / Churned'
            ELSE 'Promising / Developing'
        END AS rfm_segment
    FROM rfm_scores
)
-- Final Output: Segment Executive Rollup
SELECT 
    rfm_segment,
    COUNT(*) AS total_customers,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM rfm_segmented), 2) AS customer_pct,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_orders,
    ROUND(AVG(monetary_value), 2) AS avg_customer_spend,
    ROUND(SUM(monetary_value), 2) AS total_segment_revenue,
    ROUND(SUM(monetary_value) * 100.0 / (SELECT SUM(monetary_value) FROM rfm_segmented), 2) AS revenue_contribution_pct
FROM rfm_segmented
GROUP BY rfm_segment
ORDER BY total_segment_revenue DESC;
