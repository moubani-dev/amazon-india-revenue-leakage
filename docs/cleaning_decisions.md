# Cleaning Decisions — Amazon Sale Report

## Source
- File: `Amazon Sale Report.csv`
- Original rows: 128,975
- Original columns: 24
- Rows after exact-duplicate removal: 128,969
- Exact duplicate rows removed: 6
- Columns excluded: index, unnamed_22

## Cleaning rules
1. Column names were standardized to snake_case.
2. Dates were parsed using the source format MM-DD-YY.
3. Quantity, amount, and postal code were converted to numeric values.
4. Blank text values were represented as missing values.
5. City and state labels were normalized for grouping.
6. The source-generated index and uninformative unnamed field were excluded.
7. Only exact duplicate rows were removed. Repeated order IDs were retained because an order may contain multiple line items.
8. Missing amounts and quantities were not automatically replaced with zero.
9. `order_outcome` groups source order statuses into analytical outcomes.
10. `is_leakage` flags returned/rejected orders, delivery exceptions, and cancelled orders with positive quantity.
11. `leaked_value` is a potential order-value exposure proxy based on the recorded amount. It is not proof of a refund, cash loss, or unrecovered revenue.
12. `has_promo` indicates whether a promotion ID is present.
13. `region` maps the shipping state to a broad Indian region. Unmapped states are labelled Unknown.
14. `order_week`, `order_weekday`, and `size_rank` support time and size analysis.
15. `mrp_gap_pct` is left missing until a validated MRP reference is joined.

## Output
- `data/processed/orders_clean.parquet`
- `data/processed/cleaned_data_quality_report.csv`

## Important limitations
- The dataset does not independently confirm payment settlement, refund amount, or actual cash loss.
- The leakage metric should be described as potential exposure until validated against financial records.
- Reference MRP and transfer-price joins are still required for pricing-gap and margin analysis.
