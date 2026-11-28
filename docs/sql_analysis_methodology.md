cat > docs/sql_analysis_methodology.md <<'MD'
# SQL Analysis Methodology

## Database
SQLite star schema containing:
- fact_order_lines
- dim_date
- dim_product
- dim_geography
- inventory
- marketplace_price_reference

## Analytical SQL
20 business queries cover:
- Overall business KPIs
- Daily and weekly delivered revenue
- Week-over-week revenue growth
- Seven-day moving average
- Cumulative revenue
- Leakage by state, category, size and fulfilment
- Top five SKUs per category
- SKU Pareto analysis
- B2B versus B2C
- Promotion versus non-promotion
- Leakage by order outcome
- Inventory versus delivered demand
- Marketplace price parity
- Category revenue contribution

## SQL Techniques
- Common Table Expressions (CTEs)
- RANK()
- LAG()
- Running totals
- Moving averages
- CASE WHEN
- HAVING
- Aggregate functions
- Two reusable analytical views

## Views
1. vw_daily_revenue
2. vw_leakage_by_outcome

## Validation
- 20 SQL statements executed successfully.
- 0 SQL execution errors.
- Both analytical views created successfully.
- Source table row counts remained unchanged.

## Important Data Limitations
- Leakage amounts represent potential exposure, not confirmed cash loss.
- Marketplace pricing uses a separate May 2022 reference dataset and cannot be reliably joined to Amazon order lines.
- Inventory snapshot date is unavailable.
- Of 38 delivered non-promo lines, 30 have zero amount and 8 have missing amount. Therefore, zero recorded revenue must not be interpreted as proof of zero actual revenue.
- SKU joins require care because dim_product contains duplicate SKU groups.