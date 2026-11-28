from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = ROOT / "data" / "processed" / "orders_clean.parquet"
SCHEMA_FILE = ROOT / "sql" / "schema.sql"
DB_FILE = ROOT / "data" / "processed" / "amazon_revenue.db"


def load_database():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Missing cleaned data: {INPUT_FILE}")

    df = pd.read_parquet(INPUT_FILE).reset_index(drop=True)
    df["source_row_id"] = df.index + 1

    # Convert postal codes to text identifiers, preserving missing values.
    df["ship_postal_code"] = (
        pd.to_numeric(df["ship_postal_code"], errors="coerce")
        .astype("Int64")
        .astype("string")
    )

    # --------------------------------------------------------
    # DATE DIMENSION
    # --------------------------------------------------------
    dates = pd.DataFrame({
        "full_date": sorted(df["date"].dropna().dt.strftime("%Y-%m-%d").unique())
    })
    dates["date_key"] = dates["full_date"].str.replace("-", "").astype(int)
    dates["date_value"] = pd.to_datetime(dates["full_date"])

    dates["day"] = dates["date_value"].dt.day
    dates["month"] = dates["date_value"].dt.month
    dates["month_name"] = dates["date_value"].dt.month_name()
    dates["quarter"] = dates["date_value"].dt.quarter
    dates["year"] = dates["date_value"].dt.year
    dates["week_number"] = dates["date_value"].dt.isocalendar().week.astype(int)
    dates["weekday_number"] = dates["date_value"].dt.weekday
    dates["weekday_name"] = dates["date_value"].dt.day_name()
    dates["is_weekend"] = (
        dates["weekday_number"].isin([5, 6]).astype(int)
    )

    date_dim = dates[[
        "date_key", "full_date", "day", "month", "month_name",
        "quarter", "year", "week_number", "weekday_number",
        "weekday_name", "is_weekend"
    ]].copy()

    df["date_key"] = (
        df["date"].dt.strftime("%Y%m%d").astype("Int64")
    )

    # --------------------------------------------------------
    # PRODUCT DIMENSION
    # --------------------------------------------------------
    product_columns = [
        "sku", "asin", "style", "category", "size", "size_rank"
    ]

    for col in ["color", "design_no"]:
        if col not in df.columns:
            df[col] = pd.NA

    product_columns += ["color", "design_no"]

    products = df[product_columns].drop_duplicates().reset_index(drop=True)
    products.insert(0, "product_key", range(1, len(products) + 1))

    df = df.merge(
        products[product_columns + ["product_key"]],
        on=product_columns,
        how="left",
        validate="many_to_one"
    )

    # --------------------------------------------------------
    # GEOGRAPHY DIMENSION
    # --------------------------------------------------------
    geography_columns = [
        "ship_city", "ship_state", "ship_postal_code",
        "ship_country", "region"
    ]

    geographies = (
        df[geography_columns]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    geographies.insert(
        0, "geography_key", range(1, len(geographies) + 1)
    )

    df = df.merge(
        geographies[geography_columns + ["geography_key"]],
        on=geography_columns,
        how="left",
        validate="many_to_one"
    )

    # --------------------------------------------------------
    # FACT TABLE
    # --------------------------------------------------------
    b2b = (
        df["b2b"].astype("string").str.strip().str.lower()
        .map({"true": 1, "false": 0, "1": 1, "0": 0})
    )

    fact = pd.DataFrame({
        "source_row_id": df["source_row_id"],
        "order_id": df["order_id"].astype("string"),
        "date_key": df["date_key"],
        "product_key": df["product_key"],
        "geography_key": df["geography_key"],
        "status": df["status"],
        "order_outcome": df["order_outcome"],
        "fulfilment": df["fulfilment"],
        "sales_channel": df["sales_channel"],
        "ship_service_level": df["ship_service_level"],
        "courier_status": df["courier_status"],
        "qty": df["qty"],
        "amount": df["amount"],
        "currency": df["currency"],
        "is_b2b": b2b,
        "promotion_ids": df["promotion_ids"],
        "has_promo": df["has_promo"].astype(int),
        "is_leakage": df["is_leakage"].astype(int),
        "leaked_value": df["leaked_value"]
    })

    # Convert pandas missing values to Python None for SQLite NULL.
    def clean_value(value):
        if pd.isna(value):
            return None
        if hasattr(value, "item"):
            return value.item()
        return value

    # Rebuild the database on each run to prevent duplicate records.
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        conn.executescript("""
            DROP TABLE IF EXISTS fact_order_lines;
            DROP TABLE IF EXISTS inventory;
            DROP TABLE IF EXISTS price_list;
            DROP TABLE IF EXISTS dim_product;
            DROP TABLE IF EXISTS dim_date;
            DROP TABLE IF EXISTS dim_geography;
            DROP TABLE IF EXISTS schema_metadata;
        """)

        conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

        date_dim.to_sql("dim_date", conn, if_exists="append", index=False)
        products.to_sql("dim_product", conn, if_exists="append", index=False)
        geographies.to_sql(
            "dim_geography", conn, if_exists="append", index=False
        )
        fact.to_sql(
            "fact_order_lines", conn, if_exists="append", index=False
        )

        # Verify foreign-key integrity.
        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise RuntimeError(
                f"Foreign-key violations detected: {violations[:10]}"
            )

        # Verify loaded record counts.
        print("\nDATABASE LOAD SUMMARY")
        for table in [
            "dim_date", "dim_product", "dim_geography",
            "fact_order_lines", "inventory", "price_list"
        ]:
            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table}: {count:,} rows")

        print("\nFACT TABLE CHECK")
        print(
            "Distinct orders:",
            conn.execute(
                "SELECT COUNT(DISTINCT order_id) FROM fact_order_lines"
            ).fetchone()[0]
        )
        print(
            "Missing amounts:",
            conn.execute(
                "SELECT COUNT(*) FROM fact_order_lines WHERE amount IS NULL"
            ).fetchone()[0]
        )
        print(
            "Potential leakage rows:",
            conn.execute(
                "SELECT COUNT(*) FROM fact_order_lines WHERE is_leakage = 1"
            ).fetchone()[0]
        )
        print("\nForeign-key violations:", len(violations))

    print(f"\nDatabase created successfully: {DB_FILE}")


if __name__ == "__main__":
    load_database()


def refresh_geography():
    """Refresh only dim_geography and its fact-table references."""

    import shutil

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Missing cleaned data: {INPUT_FILE}")

    if not DB_FILE.exists():
        raise FileNotFoundError(f"Missing database: {DB_FILE}")

    # Load the latest cleaned data in the same row order used by the loader.
    df = pd.read_parquet(INPUT_FILE).reset_index(drop=True)
    df["source_row_id"] = df.index + 1

    df["ship_postal_code"] = (
        pd.to_numeric(df["ship_postal_code"], errors="coerce")
        .astype("Int64")
        .astype("string")
    )

    geography_columns = [
        "ship_city",
        "ship_state",
        "ship_postal_code",
        "ship_country",
        "region",
    ]

    geographies = (
        df[geography_columns]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    # Preserve the existing database and take a backup first.
    backup_file = DB_FILE.with_name("amazon_revenue_before_geography_refresh.db")
    shutil.copy2(DB_FILE, backup_file)

    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        # Confirm that the existing fact table matches the cleaned data.
        fact_count = conn.execute(
            "SELECT COUNT(*) FROM fact_order_lines"
        ).fetchone()[0]

        if fact_count != len(df):
            raise RuntimeError(
                f"Row-count mismatch: database has {fact_count:,} fact rows "
                f"but cleaned data has {len(df):,} rows."
            )

        fact_ids = {
            row[0]
            for row in conn.execute(
                "SELECT source_row_id FROM fact_order_lines"
            ).fetchall()
        }

        expected_ids = set(df["source_row_id"])

        if fact_ids != expected_ids:
            raise RuntimeError(
                "source_row_id values do not match. Geography refresh stopped."
            )

        # Assign new keys above the current maximum.
        old_max_key = conn.execute(
            "SELECT COALESCE(MAX(geography_key), 0) FROM dim_geography"
        ).fetchone()[0]

        first_new_key = old_max_key + 1
        geographies.insert(
            0,
            "geography_key",
            range(first_new_key, first_new_key + len(geographies)),
        )

        # Map each original fact row to its refreshed geography key.
        geography_map = df[
            ["source_row_id"] + geography_columns
        ].merge(
            geographies[geography_columns + ["geography_key"]],
            on=geography_columns,
            how="left",
            validate="many_to_one",
        )

        if geography_map["geography_key"].isna().any():
            raise RuntimeError("Some fact rows could not be mapped to geography.")

        # Insert the new dimension rows before changing foreign keys.
        insert_sql = """
            INSERT INTO dim_geography (
                geography_key, ship_city, ship_state,
                ship_postal_code, ship_country, region
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """

        def clean_value(value):
            if pd.isna(value):
                return None
            if hasattr(value, "item"):
                return value.item()
            return value

        conn.executemany(
            insert_sql,
            [
                tuple(clean_value(value) for value in row)
                for row in geographies[
                    ["geography_key"] + geography_columns
                ].itertuples(index=False, name=None)
            ],
        )

        
        # Build a temporary mapping table for a bulk geography update.
        conn.execute("""
            CREATE TEMP TABLE geography_key_map (
                source_row_id INTEGER PRIMARY KEY,
                geography_key INTEGER NOT NULL
            )
        """)

        conn.executemany(
            """
            INSERT INTO geography_key_map (source_row_id, geography_key)
            VALUES (?, ?)
            """,
            [
                (int(source_row_id), int(geography_key))
                for source_row_id, geography_key in geography_map[
                    ["source_row_id", "geography_key"]
                ].itertuples(index=False, name=None)
            ],
        )

        # Index the fact-table lookup key so SQLite can update efficiently.
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_fact_source_row_id
            ON fact_order_lines(source_row_id)
        """)

        # Update all fact references in one SQL statement.
        conn.execute("""
            UPDATE fact_order_lines
            SET geography_key = (
                SELECT m.geography_key
                FROM geography_key_map AS m
                WHERE m.source_row_id = fact_order_lines.source_row_id
            )
            WHERE EXISTS (
                SELECT 1
                FROM geography_key_map AS m
                WHERE m.source_row_id = fact_order_lines.source_row_id
            )
        """)


        # All fact rows now reference the new dimension.
        # Remove only the old geography rows.
        conn.execute(
            "DELETE FROM dim_geography WHERE geography_key < ?",
            (first_new_key,),
        )

        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise RuntimeError(
                f"Foreign-key violations detected: {violations[:10]}"
            )

        # Final integrity checks.
        new_fact_count = conn.execute(
            "SELECT COUNT(*) FROM fact_order_lines"
        ).fetchone()[0]

        new_geo_count = conn.execute(
            "SELECT COUNT(*) FROM dim_geography"
        ).fetchone()[0]

        if new_fact_count != fact_count:
            raise RuntimeError("Fact-table row count changed unexpectedly.")

        print("\nGEOGRAPHY REFRESH SUCCESSFUL")
        print(f"Fact rows preserved: {new_fact_count:,}")
        print(f"Geography rows: {new_geo_count:,}")
        print(f"Foreign-key violations: {len(violations)}")
        print(f"Database backup: {backup_file}")

        print("\nUPDATED STATES:")
        for state, count in conn.execute(
            """
            SELECT ship_state, COUNT(*)
            FROM dim_geography
            GROUP BY ship_state
            ORDER BY ship_state
            """
        ):
            print(f"{state}: {count:,}")

