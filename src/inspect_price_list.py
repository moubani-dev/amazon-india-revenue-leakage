
import sqlite3
import pandas as pd

conn = sqlite3.connect("data/processed/amazon_revenue.db")

print("PRICE_LIST TABLE STRUCTURE")
for row in conn.execute("PRAGMA table_info(price_list)"):
    print(row)

print("\nCURRENT PRICE_LIST ROW COUNT")
print(conn.execute("SELECT COUNT(*) FROM price_list").fetchone()[0])

conn.close()

print("\nMAY 2022 SOURCE FILE")
df = pd.read_csv("data/raw/May-2022.csv")

print("Shape:", df.shape)
print("\nColumns:")
print(df.columns.tolist())

print("\nFirst 5 records:")
print(df.head().to_string(index=False))

print("\nMissing values:")
print(df.isnull().sum().to_string())
