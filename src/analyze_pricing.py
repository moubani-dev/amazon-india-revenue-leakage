
import sqlite3
import pandas as pd

DB = "data/processed/amazon_revenue.db"

with sqlite3.connect(DB) as conn:
    prices = pd.read_sql_query("""
        SELECT
            sku,
            category,
            transfer_price,
            marketplace,
            listed_price
        FROM marketplace_price_reference
    """, conn)

# Convert marketplace rows into one row per SKU.
wide = prices.pivot(
    index="sku",
    columns="marketplace",
    values="listed_price"
).reset_index()

# Get SKU-level reference information.
reference = (
    prices.groupby("sku", as_index=False)
    .agg(
        category=("category", "first"),
        transfer_price=("transfer_price", "first")
    )
)

wide = wide.merge(reference, on="sku", how="left")

marketplaces = [
    "Ajio", "Amazon", "Amazon FBA", "Flipkart",
    "Limeroad", "Myntra", "Paytm", "Snapdeal"
]

# Use only positive, available marketplace prices.
valid_prices = wide[marketplaces].where(wide[marketplaces] > 0)

wide["valid_marketplace_count"] = valid_prices.count(axis=1)
wide["lowest_listed_price"] = valid_prices.min(axis=1)
wide["highest_listed_price"] = valid_prices.max(axis=1)

wide["price_spread_pct"] = (
    (wide["highest_listed_price"] - wide["lowest_listed_price"])
    / wide["lowest_listed_price"] * 100
).where(
    (wide["lowest_listed_price"] > 0) &
    (wide["valid_marketplace_count"] >= 2)
)

wide["parity_flag"] = wide["price_spread_pct"] > 10

# Indicative margin proxy using Amazon MRP and transfer price.
wide["amazon_mrp_margin_proxy_pct"] = (
    (wide["Amazon"] - wide["transfer_price"])
    / wide["Amazon"] * 100
).where(
    (wide["Amazon"] > 0) &
    (wide["transfer_price"] > 0)
)

wide["amazon_mrp_markup_pct"] = (
    (wide["Amazon"] - wide["transfer_price"])
    / wide["transfer_price"] * 100
).where(
    (wide["Amazon"] > 0) &
    (wide["transfer_price"] > 0)
)

# Save detailed SKU-level analysis.
output = "data/processed/marketplace_pricing_analysis.csv"
wide.to_csv(output, index=False)

# Summary metrics.
print("PRICING ANALYSIS SUMMARY")
print("Total SKUs:", len(wide))
print("SKUs with at least 2 valid marketplace prices:",
      (wide["valid_marketplace_count"] >= 2).sum())
print("SKUs with price spread above 10%:",
      wide["parity_flag"].sum())
print("SKUs with valid Amazon MRP and transfer price:",
      wide["amazon_mrp_margin_proxy_pct"].notna().sum())

print("\nPRICE SPREAD SUMMARY")
print(wide["price_spread_pct"].describe().round(2))

print("\nMARGIN PROXY SUMMARY")
print(wide["amazon_mrp_margin_proxy_pct"].describe().round(2))

print("\nHIGHEST PRICE SPREAD SKUs")
print(
    wide.nlargest(10, "price_spread_pct")[
        ["sku", "lowest_listed_price", "highest_listed_price",
         "price_spread_pct", "valid_marketplace_count"]
    ].to_string(index=False)
)

print("\nOUTPUT SAVED:", output)
