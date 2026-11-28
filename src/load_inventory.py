
import sqlite3
import pandas as pd

DB = "data/processed/amazon_revenue.db"
SOURCE = "data/processed/inventory_clean.parquet"

inventory = pd.read_parquet(SOURCE)
conn = sqlite3.connect(DB)
conn.execute("PRAGMA foreign_keys = ON")

try:
    existing = conn.execute(
        "SELECT COUNT(*) FROM inventory"
    ).fetchone()[0]

    if existing != 0:
        raise RuntimeError(
            f"Inventory already has {existing} rows. Stopping."
        )

    fact_before = conn.execute(
        "SELECT COUNT(*) FROM fact_order_lines"
    ).fetchone()[0]

    product_rows = conn.execute("""
        SELECT sku, MIN(product_key), COUNT(*)
        FROM dim_product
        WHERE sku IS NOT NULL
        GROUP BY sku
    """).fetchall()

    product_map = {
        sku: key for sku, key, count in product_rows if count == 1
    }
    product_counts = {
        sku: count for sku, key, count in product_rows
    }

    records = []
    mapped = ambiguous = unmatched = 0

    for row in inventory.itertuples(index=False):
        sku = row.sku_key
        count = product_counts.get(sku, 0)

        if count == 1:
            product_key = product_map[sku]
            mapped += 1
        elif count > 1:
            product_key = None
            ambiguous += 1
        else:
            product_key = None
            unmatched += 1

        records.append((
            product_key,
            sku,
            row.design_no,
            row.category,
            row.size,
            row.color,
            int(row.stock_units),
            None,
            "Sale Report.csv"
        ))

    with conn:
        conn.executemany("""
            INSERT INTO inventory (
                product_key, sku, design_no, category,
                size, color, stock_quantity, snapshot_date,
                source_file
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, records)

    inventory_after = conn.execute(
        "SELECT COUNT(*) FROM inventory"
    ).fetchone()[0]

    fact_after = conn.execute(
        "SELECT COUNT(*) FROM fact_order_lines"
    ).fetchone()[0]

    stock_total = conn.execute(
        "SELECT SUM(stock_quantity) FROM inventory"
    ).fetchone()[0]

    fk_errors = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    print("INVENTORY DATABASE LOAD RESULTS")
    print("Inserted rows:", inventory_after)
    print("Mapped product keys:", mapped)
    print("Ambiguous SKUs:", ambiguous)
    print("Unmatched SKUs:", unmatched)
    print("Total stock units:", stock_total)
    print("Fact rows before:", fact_before)
    print("Fact rows after:", fact_after)
    print("Foreign key violations:", len(fk_errors))

    assert inventory_after == 9165
    assert mapped == 6614
    assert ambiguous == 4
    assert unmatched == 2547
    assert fact_before == fact_after == 128969
    assert len(fk_errors) == 0

    print("\nSUCCESS: All validations passed.")

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
