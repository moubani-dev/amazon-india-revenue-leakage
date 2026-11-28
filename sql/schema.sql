-- ============================================================
-- AMAZON INDIA REVENUE LEAKAGE & PROFITABILITY COMMAND CENTER
-- SQLite Star Schema
-- ============================================================

PRAGMA foreign_keys = ON;

-- 1. DATE DIMENSION
CREATE TABLE IF NOT EXISTS dim_date (
    date_key        INTEGER PRIMARY KEY,  -- YYYYMMDD
    full_date       TEXT NOT NULL UNIQUE,
    day             INTEGER,
    month           INTEGER,
    month_name      TEXT,
    quarter         INTEGER,
    year            INTEGER,
    week_number     INTEGER,
    weekday_number  INTEGER,
    weekday_name    TEXT,
    is_weekend      INTEGER CHECK (is_weekend IN (0, 1))
);

-- 2. PRODUCT DIMENSION
CREATE TABLE IF NOT EXISTS dim_product (
    product_key     INTEGER PRIMARY KEY AUTOINCREMENT,
    sku             TEXT,
    asin            TEXT,
    style           TEXT,
    category        TEXT,
    size            TEXT,
    size_rank       INTEGER,
    color           TEXT,
    design_no       TEXT
);

-- 3. GEOGRAPHY DIMENSION
CREATE TABLE IF NOT EXISTS dim_geography (
    geography_key   INTEGER PRIMARY KEY AUTOINCREMENT,
    ship_city       TEXT,
    ship_state      TEXT,
    ship_postal_code TEXT,
    ship_country    TEXT,
    region          TEXT
);

-- 4. CENTRAL FACT TABLE: ORDER LINES
CREATE TABLE IF NOT EXISTS fact_order_lines (
    order_line_key  INTEGER PRIMARY KEY AUTOINCREMENT,
    source_row_id   INTEGER,
    order_id        TEXT NOT NULL,
    date_key        INTEGER,
    product_key     INTEGER,
    geography_key   INTEGER,

    status          TEXT,
    order_outcome   TEXT,
    fulfilment      TEXT,
    sales_channel   TEXT,
    ship_service_level TEXT,
    courier_status  TEXT,

    qty             INTEGER,
    amount          REAL,
    currency        TEXT,
    is_b2b          INTEGER CHECK (is_b2b IN (0, 1)),
    promotion_ids   TEXT,

    has_promo       INTEGER CHECK (has_promo IN (0, 1)),
    is_leakage      INTEGER CHECK (is_leakage IN (0, 1)),
    leaked_value    REAL,

    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
    FOREIGN KEY (geography_key) REFERENCES dim_geography(geography_key)
);

-- 5. INVENTORY REFERENCE / SNAPSHOT TABLE
CREATE TABLE IF NOT EXISTS inventory (
    inventory_key   INTEGER PRIMARY KEY AUTOINCREMENT,
    product_key     INTEGER,
    sku             TEXT,
    design_no       TEXT,
    category        TEXT,
    size            TEXT,
    color           TEXT,
    stock_quantity  INTEGER,
    snapshot_date   TEXT,
    source_file     TEXT,

    FOREIGN KEY (product_key) REFERENCES dim_product(product_key)
);

-- 6. PRICE LIST REFERENCE TABLE
CREATE TABLE IF NOT EXISTS price_list (
    price_key       INTEGER PRIMARY KEY AUTOINCREMENT,
    product_key     INTEGER,
    sku             TEXT,
    style           TEXT,
    category        TEXT,
    size            TEXT,
    mrp             REAL,
    selling_price   REAL,
    transfer_price  REAL,
    effective_date  TEXT,
    source_file     TEXT,

    FOREIGN KEY (product_key) REFERENCES dim_product(product_key)
);


-- 7. MARKETPLACE PRICE REFERENCE TABLE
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
);

-- Helpful indexes for analysis and dashboard filters.
CREATE INDEX IF NOT EXISTS idx_fact_order_id
    ON fact_order_lines(order_id);

CREATE INDEX IF NOT EXISTS idx_fact_date
    ON fact_order_lines(date_key);

CREATE INDEX IF NOT EXISTS idx_fact_product
    ON fact_order_lines(product_key);

CREATE INDEX IF NOT EXISTS idx_fact_geography
    ON fact_order_lines(geography_key);

CREATE INDEX IF NOT EXISTS idx_fact_status
    ON fact_order_lines(status);

CREATE INDEX IF NOT EXISTS idx_inventory_sku
    ON inventory(sku);

CREATE INDEX IF NOT EXISTS idx_price_list_sku
    ON price_list(sku);

-- Schema version for project documentation.
CREATE TABLE IF NOT EXISTS schema_metadata (
    metadata_key    TEXT PRIMARY KEY,
    metadata_value  TEXT
);

INSERT OR REPLACE INTO schema_metadata
    (metadata_key, metadata_value)
VALUES
    ('schema_version', '1.0'),
    ('project', 'Amazon India Revenue Leakage & Profitability Command Center');
