
import sqlite3
import pandas as pd

DB_PATH = "data/processed/amazon_revenue.db"
OUTPUT_PATH = "data/processed/inventory_analysis.csv"
OBSERVATION_DAYS = 91

conn = sqlite3.connect(DB_PATH)

# Aggregate delivered demand at SKU level first.
demand = pd.read_sql_query("""
    SELECT
        p.sku,
        SUM(f.qty) AS delivered_units,
        SUM(f.amount) AS delivered_revenue,
        COUNT(*) AS delivered_lines,
        SUM(CASE WHEN f.amount IS NULL THEN 1 ELSE 0 END)
            AS missing_amount_lines
    FROM fact_order_lines f
    JOIN dim_product p
        ON f.product_key = p.product_key
    WHERE f.order_outcome = 'delivered'
      AND f.qty > 0
    GROUP BY p.sku
""", conn)

inventory = pd.read_sql_query("""
    SELECT
        sku,
        design_no,
        category,
        size,
        color,
        stock_quantity
    FROM inventory
""", conn)

conn.close()

# Join only after demand has been aggregated to one row per SKU.
result = inventory.merge(demand, on="sku", how="left")

result["delivered_units"] = result["delivered_units"].fillna(0)
result["delivered_revenue"] = result["delivered_revenue"].fillna(0)
result["delivered_lines"] = result["delivered_lines"].fillna(0)
result["missing_amount_lines"] = (
    result["missing_amount_lines"].fillna(0)
)

# Historical average daily demand and days of cover.
result["avg_daily_demand"] = (
    result["delivered_units"] / OBSERVATION_DAYS
)

result["days_of_cover"] = (
    result["stock_quantity"] / result["avg_daily_demand"]
).where(result["avg_daily_demand"] > 0)

# ABC classification based on delivered revenue.
result = result.sort_values(
    "delivered_revenue", ascending=False
).reset_index(drop=True)

total_revenue = result["delivered_revenue"].sum()

result["cumulative_revenue_pct"] = (
    result["delivered_revenue"].cumsum() / total_revenue * 100
    if total_revenue > 0 else 0
)

result["abc_class"] = "C"
result.loc[result["cumulative_revenue_pct"] <= 95, "abc_class"] = "B"
result.loc[result["cumulative_revenue_pct"] <= 80, "abc_class"] = "A"

# Stock-out risk classification.
def classify_stock(row):
    if row["delivered_units"] == 0:
        return "No recorded demand"
    if row["days_of_cover"] < 7:
        return "Critical"
    if row["days_of_cover"] < 14:
        return "High"
    if row["days_of_cover"] < 30:
        return "Medium"
    return "Low"

result["stockout_risk"] = result.apply(classify_stock, axis=1)

result.to_csv(OUTPUT_PATH, index=False)

print("INVENTORY ANALYSIS COMPLETED")
print("Inventory SKUs:", len(result))
print("SKUs with delivered demand:", (result["delivered_units"] > 0).sum())
print("SKUs with no recorded demand:", (result["delivered_units"] == 0).sum())
print("Total stock units:", result["stock_quantity"].sum())

print("\nABC CLASSIFICATION")
print(result["abc_class"].value_counts().sort_index())

print("\nSTOCK-OUT RISK")
print(result["stockout_risk"].value_counts())

print("\nOUTPUT SAVED:", OUTPUT_PATH)

