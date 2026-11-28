from pathlib import Path
import re
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "Amazon Sale Report.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
DOCS_DIR = ROOT / "docs"


def standardize_column(name):
    """Convert column names to consistent snake_case."""
    name = str(name).strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return re.sub(r"_+", "_", name).strip("_")

STATE_ALIASES = {
    "new delhi": "Delhi",
    "rajshthan": "Rajasthan",
    "rajsthan": "Rajasthan",
    "rj": "Rajasthan",
    "orissa": "Odisha",
    "pondicherry": "Puducherry",
    "jammu & kashmir": "Jammu and Kashmir",
    "andaman & nicobar": "Andaman and Nicobar Islands",
    "punjab/mohali/zirakpur": "Punjab",
    "pb": "Punjab",
    "nl": "Nagaland",
    "ar": "Arunachal Pradesh",
    "dadra and nagar": "Dadra and Nagar Haveli and Daman and Diu",
}

CITY_ALIASES = {
    "bangalore": "Bengaluru",
}


STATE_REGIONS = {
    "andhra pradesh": "South",
    "karnataka": "South",
    "kerala": "South",
    "tamil nadu": "South",
    "telangana": "South",
    "puducherry": "South",
    "goa": "West",
    "gujarat": "West",
    "maharashtra": "West",
    "rajasthan": "West",
    "dadra and nagar haveli and daman and diu": "West",
    "delhi": "North",
    "haryana": "North",
    "himachal pradesh": "North",
    "jammu and kashmir": "North",
    "ladakh": "North",
    "lakshadweep": "South",
    "punjab": "North",
    "uttarakhand": "North",
    "uttar pradesh": "North",
    "chandigarh": "North",
    "bihar": "East",
    "jharkhand": "East",
    "odisha": "East",
    "west bengal": "East",
    "andaman and nicobar islands": "East",
    "chhattisgarh": "Central",
    "madhya pradesh": "Central",
    "assam": "Northeast",
    "arunachal pradesh": "Northeast",
    "manipur": "Northeast",
    "meghalaya": "Northeast",
    "mizoram": "Northeast",
    "nagaland": "Northeast",
    "sikkim": "Northeast",
    "tripura": "Northeast",
}


def clean_orders():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Source file not found: {RAW_FILE}\n"
            "Check that the Amazon CSV is inside data/raw/."
        )

    # Load the source without changing the original CSV.
    df = pd.read_csv(RAW_FILE, low_memory=False)
    original_rows = len(df)
    original_columns = len(df.columns)

    # Standardize column names.
    df.columns = [standardize_column(c) for c in df.columns]

        # Detect duplicate business records while ignoring the source-generated index.
    duplicate_subset = [
        col for col in df.columns if col != "index"
    ]

    exact_duplicates = int(
        df.duplicated(subset=duplicate_subset).sum()
    )

    df = df.drop_duplicates(
        subset=duplicate_subset
    ).copy()

    # Remove source-generated index and uninformative unnamed field.
    removed_columns = []
    for col in ["index", "unnamed_22"]:
        if col in df.columns:
            df = df.drop(columns=col)
            removed_columns.append(col)

    # Parse order dates using the verified source format: MM-DD-YY.
    if "date" in df.columns:
        df["date"] = pd.to_datetime(
            df["date"], format="%m-%d-%y", errors="coerce"
        )

    # Convert numeric fields without replacing missing values with zero.
    for col in ["qty", "amount", "ship_postal_code"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Standardize selected text fields.
    text_columns = [
        "status", "fulfilment", "sales_channel", "ship_service_level",
        "style", "sku", "category", "size", "asin", "courier_status",
        "currency", "ship_city", "ship_state", "ship_country",
        "promotion_ids", "fulfilled_by",
    ]

    for col in text_columns:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()
            df[col] = df[col].replace("", pd.NA)

    # Normalize state and city labels using documented aliases.
    if "ship_state" in df.columns:
        state_key = df["ship_state"].str.strip().str.lower()
        df["ship_state"] = (
            state_key.map(STATE_ALIASES)
            .fillna(df["ship_state"].str.strip().str.title())
        )

    if "ship_city" in df.columns:
        city_key = (
            df["ship_city"]
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
            .str.lower()
        )
        df["ship_city"] = (
            city_key.map(CITY_ALIASES)
            .fillna(city_key.str.title())
        )

    # Create a conservative order outcome classification.
    status = df["status"].fillna("").str.strip().str.lower()
    qty = df["qty"] if "qty" in df.columns else pd.Series(
        pd.NA, index=df.index, dtype="Float64"
    )

    df["order_outcome"] = "other"

    df.loc[status.eq("shipped - delivered to buyer"), "order_outcome"] = "delivered"
    df.loc[status.eq("cancelled") & qty.fillna(0).eq(0), "order_outcome"] = "cancelled_zero_qty"
    df.loc[status.eq("cancelled") & qty.gt(0), "order_outcome"] = "cancelled_positive_qty"

    return_statuses = [
        "shipped - returned to seller",
        "shipped - returning to seller",
        "shipped - rejected by buyer",
    ]
    df.loc[status.isin(return_statuses), "order_outcome"] = "return_or_rejection"

    df.loc[
        status.isin(["shipped - lost in transit", "shipped - damaged"]),
        "order_outcome",
    ] = "delivery_exception"

    df.loc[
        status.isin([
            "shipped",
            "shipped - picked up",
            "shipped - out for delivery",
            "shipping",
        ]),
        "order_outcome",
    ] = "in_transit"

    df.loc[
        status.isin(["pending", "pending - waiting for pick up"]),
        "order_outcome",
    ] = "pending"

    # Leakage means potential order-value exposure, not confirmed cash loss.
    leakage_statuses = return_statuses + [
        "shipped - lost in transit",
        "shipped - damaged",
    ]

    df["is_leakage"] = (
        status.isin(leakage_statuses)
        | (status.eq("cancelled") & qty.gt(0))
    )

    if "amount" in df.columns:
        df["leaked_value"] = df["amount"].where(df["is_leakage"], 0)
    else:
        df["leaked_value"] = pd.NA

    # Promotion indicator.
    if "promotion_ids" in df.columns:
        promo = df["promotion_ids"].fillna("").str.strip()
        df["has_promo"] = promo.ne("")
    else:
        df["has_promo"] = False

    # Map states to broad regions; unknown or missing states remain Unknown.
    if "ship_state" in df.columns:
        state_key = df["ship_state"].fillna("").str.strip().str.lower()
        df["region"] = state_key.map(STATE_REGIONS).fillna("Unknown")
    else:
        df["region"] = "Unknown"

    # Calendar features.
    if "date" in df.columns:
        df["order_week"] = df["date"].dt.to_period("W").astype("string")
        df["order_weekday"] = df["date"].dt.day_name().astype("string")
    else:
        df["order_week"] = pd.NA
        df["order_weekday"] = pd.NA

    # Apparel size ordering for product analysis.
    size_ranks = {
        "FREE": 0, "XS": 1, "S": 2, "M": 3, "L": 4, "XL": 5,
        "XXL": 6, "3XL": 7, "4XL": 8, "5XL": 9, "6XL": 10,
    }

    if "size" in df.columns:
        df["size_rank"] = (
            df["size"].str.upper().map(size_ranks).astype("Int64")
        )
    else:
        df["size_rank"] = pd.Series(pd.NA, index=df.index, dtype="Int64")

    # Requires a validated reference MRP; do not invent one.
    df["mrp_gap_pct"] = pd.NA

    # Create a column-level cleaning summary.
    quality_rows = []
    for col in df.columns:
        quality_rows.append({
            "column": col,
            "data_type": str(df[col].dtype),
            "total_rows": len(df),
            "null_count": int(df[col].isna().sum()),
            "null_percentage": round(df[col].isna().mean() * 100, 2),
            "unique_values": int(df[col].nunique(dropna=True)),
        })

    pd.DataFrame(quality_rows).to_csv(
        OUTPUT_DIR / "cleaned_data_quality_report.csv", index=False
    )

    # Save the cleaned analytical dataset.
    output_file = OUTPUT_DIR / "orders_clean.parquet"
    df.to_parquet(output_file, index=False)

    # Record decisions and row counts.
    decisions = f"""# Cleaning Decisions — Amazon Sale Report

## Source
- File: `Amazon Sale Report.csv`
- Original rows: {original_rows:,}
- Original columns: {original_columns}
- Rows after exact-duplicate removal: {len(df):,}
- Exact duplicate rows removed: {exact_duplicates:,}
- Columns excluded: {", ".join(removed_columns) if removed_columns else "None"}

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
"""

    (DOCS_DIR / "cleaning_decisions.md").write_text(
        decisions, encoding="utf-8"
    )

    print("\nCLEANING COMPLETED")
    print(f"Original rows: {original_rows:,}")
    print(f"Final rows: {len(df):,}")
    print(f"Exact duplicates removed: {exact_duplicates:,}")
    print(f"Final columns: {len(df.columns)}")
    print(f"Potential leakage rows: {int(df['is_leakage'].sum()):,}")
    print(f"Potential leakage value: ₹{df['leaked_value'].sum(skipna=True):,.2f}")
    print(f"\nSaved: {output_file}")
    print(f"Saved: {OUTPUT_DIR / 'cleaned_data_quality_report.csv'}")
    print(f"Saved: {DOCS_DIR / 'cleaning_decisions.md'}")


if __name__ == "__main__":
    clean_orders()
