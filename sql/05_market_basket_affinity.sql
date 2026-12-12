-- ====================================================================
-- 05: Market Basket & Cross-Sell Product Affinity Analysis
-- Technique: Self-Joins on Line Items, Association Counts, Co-occurrence
-- Business Goal: Identify SKU Pairs for Bundle Recommendations & Merchandising
-- ====================================================================

WITH order_product_pairs AS (
    SELECT 
        item_a.order_key,
        p_a.product_name AS product_a,
        p_a.category AS category_a,
        p_b.product_name AS product_b,
        p_b.category AS category_b
    FROM fact_order_items item_a
    INNER JOIN fact_order_items item_b 
        ON item_a.order_key = item_b.order_key 
        AND item_a.product_key < item_b.product_key -- Prevent self-matching and duplicate symmetric pairs (A,B vs B,A)
    INNER JOIN dim_product p_a ON item_a.product_key = p_a.product_key
    INNER JOIN dim_product p_b ON item_b.product_key = p_b.product_key
),
pair_frequencies AS (
    SELECT 
        product_a,
        category_a,
        product_b,
        category_b,
        COUNT(DISTINCT order_key) AS times_bought_together
    FROM order_product_pairs
    GROUP BY product_a, category_a, product_b, category_b
),
total_multi_item_orders AS (
    SELECT COUNT(DISTINCT order_key) AS total_baskets
    FROM (
        SELECT order_key
        FROM fact_order_items
        GROUP BY order_key
        HAVING COUNT(*) > 1
    )
)
SELECT 
    pf.product_a,
    pf.category_a,
    pf.product_b,
    pf.category_b,
    pf.times_bought_together,
    ROUND((pf.times_bought_together * 100.0 / tmo.total_baskets), 2) AS co_purchase_support_pct,
    CASE 
        WHEN pf.category_a = pf.category_b THEN 'Intra-Category Upsell'
        ELSE 'Cross-Category Bundle Opportunity'
    END AS strategic_recommendation
FROM pair_frequencies pf
CROSS JOIN total_multi_item_orders tmo
WHERE pf.times_bought_together >= 5
ORDER BY pf.times_bought_together DESC
LIMIT 20;
