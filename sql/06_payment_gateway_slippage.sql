-- ====================================================================
-- 06: Payment Gateway Slippage, Fees & Failure Revenue Leakage
-- Technique: Aggregations, Conditional Pivoting, Fee % Leakage Analysis
-- Business Goal: Diagnose Payment Processor Drop-Offs & Checkout Friction
-- ====================================================================

WITH gateway_metrics AS (
    SELECT 
        pm.method_name AS payment_method,
        pm.method_category,
        ch.channel_name AS sales_channel,
        COUNT(p.payment_key) AS total_transactions,
        SUM(CASE WHEN p.payment_status = 'Captured' THEN 1 ELSE 0 END) AS successful_transactions,
        SUM(CASE WHEN p.payment_status = 'Failed' THEN 1 ELSE 0 END) AS failed_transactions,
        SUM(CASE WHEN p.payment_status = 'Refunded' THEN 1 ELSE 0 END) AS refunded_transactions,
        ROUND(SUM(CASE WHEN p.payment_status = 'Captured' THEN p.amount ELSE 0 END), 2) AS captured_volume,
        ROUND(SUM(CASE WHEN p.payment_status = 'Failed' THEN p.amount ELSE 0 END), 2) AS lost_failed_volume,
        ROUND(SUM(p.gateway_fee), 2) AS total_gateway_fees
    FROM fact_payments p
    JOIN dim_payment_method pm ON p.payment_method_key = pm.payment_method_key
    JOIN fact_orders o ON p.order_key = o.order_key
    JOIN dim_channel ch ON o.channel_key = ch.channel_key
    GROUP BY pm.method_name, pm.method_category, ch.channel_name
)
SELECT 
    payment_method,
    method_category,
    sales_channel,
    total_transactions,
    successful_transactions,
    failed_transactions,
    ROUND((failed_transactions * 100.0 / total_transactions), 2) AS failure_rate_pct,
    captured_volume,
    lost_failed_volume,
    total_gateway_fees,
    ROUND((total_gateway_fees * 100.0 / NULLIF(captured_volume, 0)), 2) AS effective_fee_take_rate_pct,
    CASE 
        WHEN (failed_transactions * 100.0 / total_transactions) > 6.0 THEN 'HIGH FRICTION - Technical Audit Required'
        WHEN (failed_transactions * 100.0 / total_transactions) > 3.0 THEN 'ELEVATED - Monitor Retry Logic'
        ELSE 'OPTIMAL - Healthy Conversion'
    END AS gateway_health_status
FROM gateway_metrics
ORDER BY lost_failed_volume DESC;
