"""
generate_raw_data.py
---------------------
Generates a SYNTHETIC e-commerce sales dataset that intentionally contains
real-world data-quality problems (missing values, duplicates, inconsistent
casing, invalid values, mixed date formats) so the cleaning notebook has
genuine issues to fix.

Run once to (re)create data/raw_sales_data.csv
"""

import numpy as np
import pandas as pd
import random

np.random.seed(42)
random.seed(42)

N_ROWS = 3000

customers = [f"CUST{str(i).zfill(4)}" for i in range(1, 401)]
customer_names = [
    "Aarav Sharma", "Priya Patel", "Rohan Mehta", "Ananya Iyer", "Vikram Singh",
    "Sneha Reddy", "Karan Kapoor", "Isha Nair", "Arjun Rao", "Divya Menon",
    "John Smith", "Emily Clark", "Michael Brown", "Sarah Davis", "David Wilson",
    "Laura Miller", "James Taylor", "Olivia Moore", "Daniel Anderson", "Sophia Thomas"
]
customer_name_map = {c: random.choice(customer_names) for c in customers}

products_by_category = {
    "Electronics": ["Wireless Mouse", "Bluetooth Speaker", "Laptop Stand", "USB-C Hub",
                    "Noise Cancelling Headphones", "Smartwatch", "Portable SSD", "Webcam"],
    "Clothing": ["Men's T-Shirt", "Women's Jeans", "Winter Jacket", "Running Shoes",
                 "Formal Shirt", "Summer Dress", "Sports Cap", "Woolen Sweater"],
    "Home & Kitchen": ["Non-Stick Pan", "Blender", "LED Desk Lamp", "Vacuum Cleaner",
                       "Coffee Maker", "Dinner Set", "Air Fryer", "Bedsheet Set"],
    "Books": ["Fiction Novel", "Self-Help Book", "Cookbook", "Children's Storybook",
              "Biography", "Business Strategy Book"],
    "Beauty & Personal Care": ["Face Wash", "Shampoo", "Moisturizer", "Perfume",
                               "Lipstick Set", "Electric Trimmer"],
    "Sporting Goods": ["Yoga Mat", "Dumbbell Set", "Cricket Bat", "Football",
                       "Cycling Helmet", "Resistance Bands"],
}
categories = list(products_by_category.keys())

regions = ["North", "South", "East", "West", "Central"]
region_variants = {  # inconsistent casing/spacing to simulate messy input
    "North": ["North", "north", " North", "NORTH"],
    "South": ["South", "south ", "South"],
    "East": ["East", "east", "EAST"],
    "West": ["West", "west", " West "],
    "Central": ["Central", "central", "Central "],
}

rows = []
start_date = pd.Timestamp("2023-01-01")
end_date = pd.Timestamp("2024-12-31")
date_range_days = (end_date - start_date).days

date_formats = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"]

for i in range(1, N_ROWS + 1):
    order_id = f"ORD{str(i).zfill(5)}"
    cust_id = random.choice(customers)
    cust_name = customer_name_map[cust_id]

    category = random.choice(categories)
    product = random.choice(products_by_category[category])

    region = random.choice(region_variants[random.choice(regions)])

    # Random date, formatted inconsistently on purpose
    rand_day = random.randint(0, date_range_days)
    order_date_dt = start_date + pd.Timedelta(days=rand_day)
    fmt = random.choice(date_formats)
    order_date = order_date_dt.strftime(fmt)

    quantity = random.randint(1, 10)
    unit_price = round(random.uniform(5, 500), 2)
    sales_amount = round(unit_price * quantity, 2)

    discount = round(random.choice([0, 0, 0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3]), 2)
    cost_ratio = random.uniform(0.5, 0.85)  # cost as a fraction of sales
    profit = round(sales_amount * (1 - discount) - sales_amount * cost_ratio, 2)

    rows.append({
        "Order ID": order_id,
        "Order Date": order_date,
        "Customer ID": cust_id,
        "Customer Name": cust_name,
        "Product": product,
        "Category": category,
        "Region": region,
        "Sales Amount": sales_amount,
        "Quantity": quantity,
        "Profit": profit,
        "Discount": discount,
    })

df = pd.DataFrame(rows)

# ---- Inject data quality issues on purpose ----

# 1. Missing values in several columns
for col, frac in [("Customer Name", 0.02), ("Sales Amount", 0.015),
                   ("Profit", 0.015), ("Discount", 0.02), ("Region", 0.01),
                   ("Quantity", 0.01)]:
    idx = df.sample(frac=frac, random_state=random.randint(1, 9999)).index
    df.loc[idx, col] = np.nan

# 2. Duplicate rows (exact duplicates)
dupes = df.sample(n=40, random_state=7)
df = pd.concat([df, dupes], ignore_index=True)

# 3. Invalid / inconsistent values
neg_idx = df.sample(n=15, random_state=11).index
df.loc[neg_idx, "Sales Amount"] = -abs(df.loc[neg_idx, "Sales Amount"])

neg_qty_idx = df.sample(n=10, random_state=12).index
df.loc[neg_qty_idx, "Quantity"] = 0

bad_discount_idx = df.sample(n=8, random_state=13).index
df.loc[bad_discount_idx, "Discount"] = 1.5  # invalid (>100%)

# 4. Inconsistent text casing in Category
cat_case_idx = df.sample(n=30, random_state=14).index
df.loc[cat_case_idx, "Category"] = df.loc[cat_case_idx, "Category"].str.upper()

# Shuffle rows so injected issues aren't clustered at the end
df = df.sample(frac=1, random_state=99).reset_index(drop=True)

df.to_csv("/home/claude/ecommerce-analytics-dashboard/data/raw_sales_data.csv", index=False)
print(f"Generated raw_sales_data.csv with {len(df)} rows")
print(df.isna().sum())
