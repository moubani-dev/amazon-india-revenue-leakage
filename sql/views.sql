-- ============================================================
-- REUSABLE ANALYTICAL VIEWS
-- ============================================================

DROP VIEW IF EXISTS vw_daily_revenue;
CREATE VIEW vw_daily_revenue AS
SELECT
    d.full_date,
    d.year,
    d.week_number,
    COUNT(f.order_line_key) AS order_lines,
    COUNT(DISTINCT f.order_id) AS distinct_orders,
    SUM(CASE WHEN f.order_outcome = 'delivered'
             THEN COALESCE(f.amount, 0) ELSE 0 END) AS delivered_revenue,
    SUM(CASE WHEN f.is_leakage = 1
             THEN COALESCE(f.leaked_value, 0) ELSE 0 END) AS potential_leakage,
    SUM(CASE WHEN f.order_outcome = 'delivered'
             THEN COALESCE(f.qty, 0) ELSE 0 END) AS delivered_units
FROM fact_order_lines f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.full_date, d.year, d.week_number;

DROP VIEW IF EXISTS vw_leakage_by_outcome;
CREATE VIEW vw_leakage_by_outcome AS
SELECT
    order_outcome,
    COUNT(*) AS order_lines,
    SUM(CASE WHEN is_leakage = 1 THEN 1 ELSE 0 END) AS leakage_lines,
    ROUND(
        100.0 * SUM(CASE WHEN is_leakage = 1 THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0), 2
    ) AS leakage_rate_pct,
    SUM(CASE WHEN is_leakage = 1
             THEN COALESCE(leaked_value, 0) ELSE 0 END)
        AS potential_leakage_value
FROM fact_order_lines
GROUP BY order_outcome;
