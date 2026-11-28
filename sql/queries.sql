-- ============================================================
-- AMAZON INDIA REVENUE LEAKAGE & PROFITABILITY COMMAND CENTER
-- SQL BUSINESS ANALYSIS
-- ============================================================

-- Q01. Overall business KPIs
SELECT
    COUNT(*) AS total_order_lines,
    COUNT(DISTINCT order_id) AS distinct_orders,
    SUM(CASE WHEN order_outcome = 'delivered'
             THEN COALESCE(amount, 0) ELSE 0 END) AS delivered_revenue,
    SUM(CASE WHEN order_outcome = 'delivered'
             THEN COALESCE(qty, 0) ELSE 0 END) AS delivered_units,
    SUM(CASE WHEN is_leakage = 1
             THEN COALESCE(leaked_value, 0) ELSE 0 END)
        AS potential_leakage_value,
    ROUND(100.0 * SUM(CASE WHEN is_leakage = 1 THEN 1 ELSE 0 END)
          / COUNT(*), 2) AS leakage_line_rate_pct
FROM fact_order_lines;

-- Q02. Daily delivered revenue
SELECT
    d.full_date,
    SUM(CASE WHEN f.order_outcome = 'delivered'
             THEN COALESCE(f.amount, 0) ELSE 0 END) AS delivered_revenue
FROM fact_order_lines f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.full_date
ORDER BY d.full_date;

-- Q03. Weekly delivered revenue
SELECT
    d.year,
    d.week_number,
    SUM(CASE WHEN f.order_outcome = 'delivered'
             THEN COALESCE(f.amount, 0) ELSE 0 END) AS delivered_revenue
FROM fact_order_lines f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year, d.week_number
ORDER BY d.year, d.week_number;

-- Q04. Week-over-week revenue growth using LAG
WITH weekly_revenue AS (
    SELECT
        d.year,
        d.week_number,
        SUM(CASE WHEN f.order_outcome = 'delivered'
                 THEN COALESCE(f.amount, 0) ELSE 0 END) AS revenue
    FROM fact_order_lines f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year, d.week_number
),
weekly_comparison AS (
    SELECT
        year,
        week_number,
        revenue,
        LAG(revenue) OVER (ORDER BY year, week_number) AS previous_week_revenue
    FROM weekly_revenue
)
SELECT
    year,
    week_number,
    ROUND(revenue, 2) AS revenue,
    ROUND(previous_week_revenue, 2) AS previous_week_revenue,
    ROUND(100.0 * (revenue - previous_week_revenue)
          / NULLIF(previous_week_revenue, 0), 2) AS wow_growth_pct
FROM weekly_comparison
ORDER BY year, week_number;

-- Q05. Seven-day moving average of daily delivered revenue
WITH daily AS (
    SELECT
        d.full_date,
        SUM(CASE WHEN f.order_outcome = 'delivered'
                 THEN COALESCE(f.amount, 0) ELSE 0 END) AS revenue
    FROM dim_date d
    LEFT JOIN fact_order_lines f ON f.date_key = d.date_key
    GROUP BY d.full_date
)
SELECT
    full_date,
    ROUND(revenue, 2) AS daily_revenue,
    ROUND(AVG(revenue) OVER (
        ORDER BY full_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2) AS moving_average_7d
FROM daily
ORDER BY full_date;

-- Q06. Cumulative delivered revenue (running total)
WITH daily AS (
    SELECT
        d.full_date,
        SUM(CASE WHEN f.order_outcome = 'delivered'
                 THEN COALESCE(f.amount, 0) ELSE 0 END) AS revenue
    FROM dim_date d
    LEFT JOIN fact_order_lines f ON f.date_key = d.date_key
    GROUP BY d.full_date
)
SELECT
    full_date,
    revenue,
    SUM(revenue) OVER (
        ORDER BY full_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_revenue
FROM daily
ORDER BY full_date;

-- Q07. Leakage rate by state
SELECT
    g.ship_state,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN f.is_leakage = 1 THEN 1 ELSE 0 END) AS leakage_lines,
    ROUND(100.0 * SUM(CASE WHEN f.is_leakage = 1 THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0), 2) AS leakage_rate_pct,
    SUM(CASE WHEN f.is_leakage = 1
             THEN COALESCE(f.leaked_value, 0) ELSE 0 END)
        AS potential_leakage_value
FROM fact_order_lines f
JOIN dim_geography g ON f.geography_key = g.geography_key
GROUP BY g.ship_state
ORDER BY potential_leakage_value DESC;

-- Q08. Leakage rate by product category
SELECT
    p.category,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN f.is_leakage = 1 THEN 1 ELSE 0 END) AS leakage_lines,
    ROUND(100.0 * SUM(CASE WHEN f.is_leakage = 1 THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0), 2) AS leakage_rate_pct,
    SUM(CASE WHEN f.is_leakage = 1
             THEN COALESCE(f.leaked_value, 0) ELSE 0 END)
        AS potential_leakage_value
FROM fact_order_lines f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY potential_leakage_value DESC;

-- Q09. Leakage rate by size
SELECT
    p.size,
    p.size_rank,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN f.is_leakage = 1 THEN 1 ELSE 0 END) AS leakage_lines,
    ROUND(100.0 * SUM(CASE WHEN f.is_leakage = 1 THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0), 2) AS leakage_rate_pct,
    SUM(CASE WHEN f.is_leakage = 1
             THEN COALESCE(f.leaked_value, 0) ELSE 0 END)
        AS potential_leakage_value
FROM fact_order_lines f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.size, p.size_rank
ORDER BY p.size_rank;

-- Q10. Leakage comparison by fulfilment
SELECT
    fulfilment,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN is_leakage = 1 THEN 1 ELSE 0 END) AS leakage_lines,
    ROUND(100.0 * SUM(CASE WHEN is_leakage = 1 THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0), 2) AS leakage_rate_pct,
    SUM(CASE WHEN is_leakage = 1
             THEN COALESCE(leaked_value, 0) ELSE 0 END)
        AS potential_leakage_value
FROM fact_order_lines
GROUP BY fulfilment
ORDER BY potential_leakage_value DESC;

-- Q11. Top five SKUs in each category using RANK
WITH sku_revenue AS (
    SELECT
        p.category,
        p.sku,
        SUM(CASE WHEN f.order_outcome = 'delivered'
                 THEN COALESCE(f.amount, 0) ELSE 0 END) AS revenue
    FROM fact_order_lines f
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.sku IS NOT NULL
    GROUP BY p.category, p.sku
),
ranked_skus AS (
    SELECT
        category,
        sku,
        revenue,
        RANK() OVER (
            PARTITION BY category ORDER BY revenue DESC
        ) AS category_rank
    FROM sku_revenue
)
SELECT category, sku, ROUND(revenue, 2) AS revenue, category_rank
FROM ranked_skus
WHERE category_rank <= 5
ORDER BY category, category_rank;

-- Q12. SKU Pareto analysis using cumulative revenue
WITH sku_revenue AS (
    SELECT
        p.sku,
        SUM(CASE WHEN f.order_outcome = 'delivered'
                 THEN COALESCE(f.amount, 0) ELSE 0 END) AS revenue
    FROM fact_order_lines f
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.sku IS NOT NULL
    GROUP BY p.sku
),
pareto AS (
    SELECT
        sku,
        revenue,
        SUM(revenue) OVER (ORDER BY revenue DESC, sku) AS cumulative_revenue,
        SUM(revenue) OVER () AS total_revenue
    FROM sku_revenue
)
SELECT
    sku,
    ROUND(revenue, 2) AS revenue,
    ROUND(cumulative_revenue, 2) AS cumulative_revenue,
    ROUND(100.0 * cumulative_revenue / NULLIF(total_revenue, 0), 2)
        AS cumulative_revenue_pct
FROM pareto
ORDER BY revenue DESC, sku;

-- Q13. B2B versus B2C performance
SELECT
    CASE WHEN is_b2b = 1 THEN 'B2B' ELSE 'B2C' END AS customer_segment,
    COUNT(*) AS order_lines,
    COUNT(DISTINCT order_id) AS distinct_orders,
    SUM(CASE WHEN order_outcome = 'delivered'
             THEN COALESCE(amount, 0) ELSE 0 END) AS delivered_revenue,
    SUM(CASE WHEN order_outcome = 'delivered'
             THEN COALESCE(qty, 0) ELSE 0 END) AS delivered_units,
    ROUND(AVG(CASE WHEN order_outcome = 'delivered'
                   THEN amount END), 2) AS average_delivered_line_value
FROM fact_order_lines
GROUP BY is_b2b;

-- Q14. Promotion versus non-promotion performance
SELECT
    CASE WHEN has_promo = 1 THEN 'Promo' ELSE 'Non-promo' END AS promotion_group,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN order_outcome = 'delivered'
             THEN COALESCE(amount, 0) ELSE 0 END) AS delivered_revenue,
    SUM(CASE WHEN order_outcome = 'delivered'
             THEN COALESCE(qty, 0) ELSE 0 END) AS delivered_units,
    SUM(CASE WHEN is_leakage = 1 THEN 1 ELSE 0 END) AS leakage_lines,
    ROUND(100.0 * SUM(CASE WHEN is_leakage = 1 THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0), 2) AS leakage_rate_pct
FROM fact_order_lines
GROUP BY has_promo;

-- Q15. Leakage breakdown by order outcome
SELECT *
FROM vw_leakage_by_outcome
ORDER BY potential_leakage_value DESC;

-- Q16. Daily revenue and leakage from the daily view
SELECT *
FROM vw_daily_revenue
ORDER BY full_date;

-- Q17. States with statistically/operationally meaningful volume
SELECT
    g.ship_state,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN f.order_outcome = 'delivered'
             THEN COALESCE(f.amount, 0) ELSE 0 END) AS delivered_revenue,
    SUM(CASE WHEN f.is_leakage = 1
             THEN COALESCE(f.leaked_value, 0) ELSE 0 END)
        AS potential_leakage_value
FROM fact_order_lines f
JOIN dim_geography g ON f.geography_key = g.geography_key
GROUP BY g.ship_state
HAVING COUNT(*) >= 100
ORDER BY potential_leakage_value DESC;

-- Q18. Inventory stock versus delivered demand by SKU
-- Aggregate order demand before joining to inventory to avoid row multiplication.
WITH delivered_demand AS (
    SELECT
        p.sku,
        SUM(CASE WHEN f.order_outcome = 'delivered'
                 THEN COALESCE(f.qty, 0) ELSE 0 END) AS delivered_units
    FROM fact_order_lines f
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.sku IS NOT NULL
    GROUP BY p.sku
)
SELECT
    i.sku,
    i.category,
    i.size,
    i.stock_quantity,
    COALESCE(d.delivered_units, 0) AS delivered_units,
    CASE
        WHEN COALESCE(d.delivered_units, 0) = 0 THEN 'No recorded demand'
        WHEN i.stock_quantity = 0 THEN 'No stock'
        ELSE 'Stock and demand recorded'
    END AS stock_demand_status
FROM inventory i
LEFT JOIN delivered_demand d ON i.sku = d.sku
ORDER BY delivered_units DESC, i.stock_quantity DESC;

-- Q19. Marketplace price spread above 10%
-- Standalone reference analysis: these SKUs do not match the order dataset.
WITH sku_prices AS (
    SELECT
        sku,
        MIN(listed_price) AS lowest_price,
        MAX(listed_price) AS highest_price,
        COUNT(listed_price) AS valid_marketplace_prices
    FROM marketplace_price_reference
    WHERE listed_price > 0
    GROUP BY sku
    HAVING COUNT(listed_price) >= 2
)
SELECT
    sku,
    lowest_price,
    highest_price,
    valid_marketplace_prices,
    ROUND(100.0 * (highest_price - lowest_price)
          / NULLIF(lowest_price, 0), 2) AS price_spread_pct
FROM sku_prices
WHERE 100.0 * (highest_price - lowest_price)
      / NULLIF(lowest_price, 0) > 10
ORDER BY price_spread_pct DESC;

-- Q20. Revenue contribution by category
SELECT
    p.category,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN f.order_outcome = 'delivered'
             THEN COALESCE(f.amount, 0) ELSE 0 END) AS delivered_revenue,
    ROUND(
        100.0 * SUM(CASE WHEN f.order_outcome = 'delivered'
                         THEN COALESCE(f.amount, 0) ELSE 0 END)
        / NULLIF((
            SELECT SUM(amount)
            FROM fact_order_lines
            WHERE order_outcome = 'delivered'
        ), 0), 2
    ) AS revenue_contribution_pct
FROM fact_order_lines f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY delivered_revenue DESC;
