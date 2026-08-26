"""
00_load_data_sqlite.py
-----------------------
Convenience script: loads data/cleaned_sales_data.csv into a local
SQLite database (sql/ecommerce.db) with column names matching the
schema used in 01_schema.sql and 02_business_questions.sql.

This lets anyone run the SQL queries immediately without installing
MySQL/PostgreSQL. Run this AFTER the cleaning notebook has produced
data/cleaned_sales_data.csv.

Usage:
    python 00_load_data_sqlite.py
"""

import pandas as pd
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "cleaned_sales_data.csv")
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ecommerce.db")

RENAME_MAP = {
    "Order ID": "order_id",
    "Order Date": "order_date",
    "Customer ID": "customer_id",
    "Customer Name": "customer_name",
    "Product": "product",
    "Category": "category",
    "Region": "region",
    "Sales Amount": "sales_amount",
    "Quantity": "quantity",
    "Profit": "profit",
    "Discount": "discount",
    "Year": "year",
    "Month": "month",
    "Month Name": "month_name",
    "Year-Month": "year_month",
    "Profit Margin": "profit_margin",
    "Customer Segment": "customer_segment",
}

def main():
    df = pd.read_csv(CSV_PATH)
    df = df.rename(columns=RENAME_MAP)

    # Keep only the columns the schema expects (drop helper columns like Discount Band)
    keep_cols = [c for c in RENAME_MAP.values() if c in df.columns]
    df = df[keep_cols]

    conn = sqlite3.connect(DB_PATH)
    df.to_sql("sales_data", conn, if_exists="replace", index=False)
    conn.close()

    print(f"Loaded {len(df)} rows into {DB_PATH} (table: sales_data)")
    print("You can now run: sqlite3 sql/ecommerce.db  then  .read sql/02_business_questions.sql")

if __name__ == "__main__":
    main()
