
import sqlite3

conn = sqlite3.connect("data/processed/amazon_revenue.db")

print("ORDER OUTCOME SUMMARY")

query = """
SELECT
    order_outcome,
    COUNT(*) AS order_lines,
    SUM(qty) AS total_units,
    SUM(CASE WHEN qty > 0 THEN 1 ELSE 0 END) AS positive_qty_lines,
    ROUND(SUM(amount), 2) AS total_amount
FROM fact_order_lines
GROUP BY order_outcome
ORDER BY total_units DESC
"""

for row in conn.execute(query):
    print(row)

print("\nDELIVERED DEMAND SUMMARY")

query = """
SELECT
    COUNT(*) AS delivered_lines,
    SUM(qty) AS delivered_units,
    COUNT(DISTINCT product_key) AS distinct_product_keys,
    ROUND(SUM(amount), 2) AS delivered_order_amount
FROM fact_order_lines
WHERE order_outcome = 'delivered'
AND qty > 0
"""

print(conn.execute(query).fetchone())

print("\nDATE RANGE")

print(conn.execute("""
    SELECT MIN(date_key), MAX(date_key),
           COUNT(DISTINCT date_key)
    FROM fact_order_lines
""").fetchone())

print("\nDELIVERED LINES WITHOUT PRODUCT KEY")

print(conn.execute("""
    SELECT COUNT(*)
    FROM fact_order_lines
    WHERE order_outcome = 'delivered'
    AND qty > 0
    AND product_key IS NULL
""").fetchone()[0])

conn.close()
