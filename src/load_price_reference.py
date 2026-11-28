
import sqlite3
import pandas as pd

SOURCE = "data/raw/May-2022.csv"
DB = "data/processed/amazon_revenue.db"

df = pd.read_csv(SOURCE)
df.columns = df.columns.str.strip()

marketplace_columns = [
    "Ajio MRP",
    "Amazon MRP",
    "Amazon FBA MRP",
    "Flipkart MRP",
    "Limeroad MRP",
    "Myntra MRP",
    "Paytm MRP",
    "Snapdeal MRP"
]

# Validate source keys and numeric values.
if df["Sku"].isna().any() or df["Sku"].duplicated().any():
    raise ValueError("Missing or duplicate SKU values in price source.")

numeric_columns = [
    "TP", "MRP Old", "Final MRP Old",
    "Weight"
] + marketplace_columns

# Convert numeric columns while preserving invalid source values
invalid_records = []

for col in numeric_columns:
    original = df[col].copy()
    converted = pd.to_numeric(original, errors="coerce")

    invalid_mask = original.notna() & converted.isna()

    for idx in df.index[invalid_mask]:
        invalid_records.append({
            "source_row": int(idx) + 2,
            "sku": df.loc[idx, "Sku"],
            "column": col,
            "original_value": str(original.loc[idx])
        })

    df[col] = converted

# Save source-data exceptions for audit
if invalid_records:
    exceptions = pd.DataFrame(invalid_records)
    exceptions.to_csv(
        "data/processed/price_reference_exceptions.csv",
        index=False
    )

    print("INVALID SOURCE VALUES:", len(invalid_records))
    print(exceptions.to_string(index=False))

# Convert eight marketplace columns into one row per SKU per marketplace.
prices = df.melt(
    id_vars=[
        "Sku", "Style Id", "Catalog", "Category",
        "Weight", "TP", "MRP Old", "Final MRP Old"
    ],
    value_vars=marketplace_columns,
    var_name="marketplace",
    value_name="listed_price"
)

prices["marketplace"] = (
    prices["marketplace"]
    .str.replace(" MRP", "", regex=False)
    .str.strip()
)

prices = prices.rename(columns={
    "Sku": "sku",
    "Style Id": "style_id",
    "Catalog": "catalog",
    "Category": "category",
    "Weight": "weight",
    "TP": "transfer_price",
    "MRP Old": "old_mrp",
    "Final MRP Old": "final_mrp"
})

prices["reference_period"] = "2022-05"
prices["source_file"] = "May-2022.csv"

with sqlite3.connect(DB) as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS marketplace_price_reference (
            price_reference_key INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT NOT NULL,
            style_id TEXT,
            catalog TEXT,
            category TEXT,
            weight REAL,
            transfer_price REAL,
            old_mrp REAL,
            final_mrp REAL,
            marketplace TEXT NOT NULL,
            listed_price REAL,
            reference_period TEXT,
            source_file TEXT,
            UNIQUE(sku, marketplace)
        )
    """)

    existing = conn.execute(
        "SELECT COUNT(*) FROM marketplace_price_reference"
    ).fetchone()[0]

    if existing > 0:
        raise ValueError(
            "Price reference table already contains data. "
            "Stopping to avoid duplicate insertion."
        )

    prices.to_sql(
        "marketplace_price_reference",
        conn,
        if_exists="append",
        index=False
    )

    print("DATABASE VALIDATION")
    print("Rows inserted:", conn.execute(
        "SELECT COUNT(*) FROM marketplace_price_reference"
    ).fetchone()[0])

    print("Unique SKUs:", conn.execute(
        "SELECT COUNT(DISTINCT sku) FROM marketplace_price_reference"
    ).fetchone()[0])

    print("Marketplaces:", conn.execute(
        "SELECT COUNT(DISTINCT marketplace) FROM marketplace_price_reference"
    ).fetchone()[0])

    print("\nROWS PER MARKETPLACE")
    for row in conn.execute("""
        SELECT marketplace, COUNT(*)
        FROM marketplace_price_reference
        GROUP BY marketplace
        ORDER BY marketplace
    """):
        print(row)

print("\nPrice reference loaded successfully.")
