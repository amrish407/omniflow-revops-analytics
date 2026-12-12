-- ====================================================================
-- 07: Product Pareto (80/20 Rule) & Margin Profitability Analysis
-- Technique: CTEs, Window Functions (SUM() OVER (ORDER BY...)), Cumulative %
-- Business Goal: Classify Catalog into Core 80% Revenue Drivers vs Long Tail
-- ====================================================================

WITH product_financials AS (
    SELECT 
        p.product_key,
        p.product_id,
        p.product_name,
        p.category,
        SUM(i.quantity) AS total_units_sold,
        ROUND(SUM(i.line_gross_revenue), 2) AS total_gross_revenue,
        ROUND(SUM(i.line_total_cost), 2) AS total_cogs,
        ROUND(SUM(i.line_gross_profit), 2) AS total_gross_profit,
        ROUND((SUM(i.line_gross_profit) * 100.0 / SUM(i.line_gross_revenue)), 2) AS realized_margin_pct
    FROM fact_order_items i
    JOIN dim_product p ON i.product_key = p.product_key
    GROUP BY p.product_key, p.product_id, p.product_name, p.category
),
ranked_catalog AS (
    SELECT 
        *,
        -- Running cumulative revenue
        SUM(total_gross_revenue) OVER (ORDER BY total_gross_revenue DESC) AS cumulative_revenue,
        -- Total catalog revenue
        SUM(total_gross_revenue) OVER () AS total_catalog_revenue,
        -- Product rank by revenue
        ROW_NUMBER() OVER (ORDER BY total_gross_revenue DESC) AS revenue_rank,
        COUNT(*) OVER () AS total_products
    FROM product_financials
)
SELECT 
    revenue_rank,
    product_id,
    product_name,
    category,
    total_units_sold,
    total_gross_revenue,
    total_gross_profit,
    realized_margin_pct,
    ROUND((cumulative_revenue * 100.0 / total_catalog_revenue), 2) AS cumulative_revenue_pct,
    CASE 
        WHEN (cumulative_revenue * 100.0 / total_catalog_revenue) <= 80.0 THEN 'Class A: Core 80% Driver'
        WHEN (cumulative_revenue * 100.0 / total_catalog_revenue) <= 95.0 THEN 'Class B: Secondary Contributor'
        ELSE 'Class C: Long-Tail / Rationalize'
    END AS pareto_class
FROM ranked_catalog
ORDER BY revenue_rank ASC;
