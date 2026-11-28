# Amazon India Revenue Leakage & Profitability Command Center

## Entity Relationship Diagram

```mermaid
erDiagram
    dim_date ||--o{ fact_order_lines : date_key
    dim_product ||--o{ fact_order_lines : product_key
    dim_geography ||--o{ fact_order_lines : geography_key
    dim_product ||--o{ inventory : product_key
    dim_product ||--o{ price_list : product_key

    dim_date {
        INTEGER date_key PK
        TEXT full_date
        INTEGER year
        INTEGER month
        TEXT weekday_name
    }

    dim_product {
        INTEGER product_key PK
        TEXT sku
        TEXT asin
        TEXT style
        TEXT category
        TEXT size
    }

    dim_geography {
        INTEGER geography_key PK
        TEXT ship_city
        TEXT ship_state
        TEXT region
    }

    fact_order_lines {
        INTEGER order_line_key PK
        TEXT order_id
        INTEGER date_key FK
        INTEGER product_key FK
        INTEGER geography_key FK
        TEXT order_outcome
        TEXT fulfilment
        INTEGER qty
        REAL amount
        INTEGER is_leakage
        REAL leaked_value
    }

    inventory {
        INTEGER inventory_key PK
        INTEGER product_key FK
        TEXT sku
        INTEGER stock_quantity
    }

    price_list {
        INTEGER price_key PK
        INTEGER product_key FK
        TEXT sku
        REAL mrp
        REAL selling_price
        REAL transfer_price
    }

    schema_metadata {
        TEXT metadata_key PK
        TEXT metadata_value
    }
```
