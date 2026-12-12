-- ====================================================================
-- 04: Financial Performance: MoM Growth, Moving Averages & Rolling Run-Rate
-- Technique: LAG(), Window Frames (ROWS BETWEEN), Cumulative SUM()
-- Business Goal: Executive P&L Revenue Velocity & Trend Smoothing
-- ====================================================================

WITH monthly_sales_summary AS (
    SELECT 
        STRFTIME('%Y-%m', d.calendar_date) AS year_month,
        COUNT(DISTINCT o.order_key) AS total_orders,
        COUNT(DISTINCT o.customer_key) AS active_buyers,
        ROUND(SUM(o.total_gross_amount), 2) AS gross_revenue,
        ROUND(SUM(o.discount_amount), 2) AS total_discounts,
        ROUND(SUM(o.refunded_amount), 2) AS total_refunds,
        ROUND(SUM(o.total_gross_amount - o.discount_amount - o.refunded_amount), 2) AS net_realized_revenue,
        ROUND(AVG(o.total_gross_amount), 2) AS avg_order_value
    FROM fact_orders o
    JOIN dim_date d ON o.order_date_key = d.date_key
    WHERE o.order_status != 'Cancelled'
    GROUP BY STRFTIME('%Y-%m', d.calendar_date)
),
financial_metrics AS (
    SELECT 
        year_month,
        total_orders,
        active_buyers,
        gross_revenue,
        net_realized_revenue,
        avg_order_value,
        -- Previous Month Revenue for MoM calculation
        LAG(net_realized_revenue, 1) OVER (ORDER BY year_month) AS prev_month_net_rev,
        -- 3-Month Trailing Moving Average (Smoothing seasonality)
        ROUND(AVG(net_realized_revenue) OVER (
            ORDER BY year_month 
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2) AS trailing_3m_moving_avg,
        -- Cumulative Cumulative Revenue to date
        ROUND(SUM(net_realized_revenue) OVER (
            ORDER BY year_month 
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ), 2) AS cumulative_run_rate
    FROM monthly_sales_summary
)
SELECT 
    year_month,
    total_orders,
    active_buyers,
    net_realized_revenue,
    prev_month_net_rev,
    ROUND(
        CASE 
            WHEN prev_month_net_rev IS NULL THEN 0.0
            ELSE ((net_realized_revenue - prev_month_net_rev) * 100.0 / prev_month_net_rev)
        END, 2
    ) AS mom_growth_pct,
    trailing_3m_moving_avg,
    cumulative_run_rate,
    ROUND(avg_order_value, 2) AS avg_order_value
FROM financial_metrics
ORDER BY year_month ASC;
