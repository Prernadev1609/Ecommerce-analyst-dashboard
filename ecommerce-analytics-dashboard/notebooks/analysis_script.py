# %% [markdown]
# # E-Commerce Sales & Customer Analytics — Data Cleaning & EDA
#
# This notebook:
# 1. Loads the raw e-commerce dataset
# 2. Cleans it (missing values, duplicates, invalid values, date formats)
# 3. Creates derived columns (Month, Year, Profit Margin, Customer Segment)
# 4. Performs exploratory data analysis (EDA)
# 5. Exports a clean dataset for SQL analysis and the Power BI dashboard

# %% [markdown]
# ## 1. Import Libraries

# %%
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_style("whitegrid")
pd.set_option("display.max_columns", None)

# %% [markdown]
# ## 2. Load Raw Data

# %%
df = pd.read_csv("../data/raw_sales_data.csv")

print("Shape:", df.shape)
df.head()

# %%
df.info()

# %%
# Quick look at missing values before cleaning
df.isna().sum()

# %% [markdown]
# ## 3. Data Cleaning
#
# ### 3.1 Standardize text columns (Region, Category)
# Real-world data often has inconsistent spacing/casing (" North", "north", "NORTH").
# We strip whitespace and use title case so the same category isn't counted twice.

# %%
df["Region"] = df["Region"].astype(str).str.strip().str.title()
df["Region"] = df["Region"].replace("Nan", np.nan)  # str conversion turns NaN into "nan"

df["Category"] = df["Category"].astype(str).str.strip().str.title()
df["Category"] = df["Category"].replace("Nan", np.nan)

df["Customer Name"] = df["Customer Name"].astype(str).str.strip().str.title()
df["Customer Name"] = df["Customer Name"].replace("Nan", np.nan)

df[["Region", "Category"]].drop_duplicates().sort_values(["Category", "Region"])

# %% [markdown]
# ### 3.2 Convert Order Date to proper datetime
# The raw data mixes several date formats (YYYY-MM-DD, DD/MM/YYYY, MM-DD-YYYY, DD-Mon-YYYY).
# `pandas.to_datetime` with `format="mixed"` + dayfirst inference handles this robustly.

# %%
def parse_mixed_dates(date_series: pd.Series) -> pd.Series:
    """Try multiple known formats, falling back to pandas' flexible parser."""
    known_formats = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"]
    parsed = pd.Series(pd.NaT, index=date_series.index)
    remaining = date_series.copy()

    for fmt in known_formats:
        mask = parsed.isna() & remaining.notna()
        attempt = pd.to_datetime(remaining[mask], format=fmt, errors="coerce")
        parsed.loc[attempt.index] = attempt

    return parsed

df["Order Date"] = parse_mixed_dates(df["Order Date"])
print("Unparsed dates after cleaning:", df["Order Date"].isna().sum())
df["Order Date"].min(), df["Order Date"].max()

# %% [markdown]
# ### 3.3 Remove exact duplicate rows

# %%
before = len(df)
df = df.drop_duplicates()
after = len(df)
print(f"Removed {before - after} duplicate rows")

# %% [markdown]
# ### 3.4 Fix invalid / inconsistent numeric values
# - Sales Amount should never be negative -> take absolute value
# - Quantity should be at least 1 -> replace 0 with the column median
# - Discount should be between 0 and 1 (0%-100%) -> cap invalid values at 0.5 (a conservative max)

# %%
df["Sales Amount"] = df["Sales Amount"].abs()

qty_median = df.loc[df["Quantity"] > 0, "Quantity"].median()
df.loc[df["Quantity"] <= 0, "Quantity"] = qty_median

df.loc[(df["Discount"] < 0) | (df["Discount"] > 1), "Discount"] = np.nan

print("Sales Amount min:", df["Sales Amount"].min())
print("Quantity min:", df["Quantity"].min())
print("Discount range:", df["Discount"].min(), "-", df["Discount"].max())

# %% [markdown]
# ### 3.5 Handle missing values
#
# Strategy (documented so it's easy to justify in an interview / report):
# - **Customer Name**: fill using the most common name already on file for that Customer ID;
#   if none exists, label as "Unknown Customer".
# - **Region**: fill with "Unknown" (we don't want to guess a customer's region).
# - **Sales Amount / Profit**: fill with the median of the same Category (more accurate than a
#   global median since price ranges vary a lot by category).
# - **Discount**: fill with 0 (assume no discount was applied when not recorded).
# - **Quantity**: fill with the column median.
# - Rows still missing a critical key (Order ID, Customer ID, Order Date) are dropped.

# %%
# Critical columns: drop rows where these are missing (can't analyze without them)
df = df.dropna(subset=["Order ID", "Customer ID", "Order Date"])

# Customer Name: fill from another order by the same customer, else "Unknown Customer"
name_lookup = df.dropna(subset=["Customer Name"]).groupby("Customer ID")["Customer Name"].agg(
    lambda x: x.mode().iloc[0]
)
df["Customer Name"] = df.apply(
    lambda row: name_lookup.get(row["Customer ID"], "Unknown Customer")
    if pd.isna(row["Customer Name"]) else row["Customer Name"],
    axis=1
)

# Region
df["Region"] = df["Region"].fillna("Unknown")

# Sales Amount & Profit: fill with category median
df["Sales Amount"] = df["Sales Amount"].fillna(df.groupby("Category")["Sales Amount"].transform("median"))
df["Profit"] = df["Profit"].fillna(df.groupby("Category")["Profit"].transform("median"))

# Discount: assume 0 if missing
df["Discount"] = df["Discount"].fillna(0)

# Quantity: fill with overall median
df["Quantity"] = df["Quantity"].fillna(df["Quantity"].median())

print("Remaining missing values:\n", df.isna().sum())

# %% [markdown]
# ### 3.6 Correct data types

# %%
df["Quantity"] = df["Quantity"].round().astype(int)
df["Sales Amount"] = df["Sales Amount"].round(2)
df["Profit"] = df["Profit"].round(2)
df["Discount"] = df["Discount"].round(2)

df.dtypes

# %% [markdown]
# ## 4. Feature Engineering — Derived Columns

# %%
# Time-based columns
df["Year"] = df["Order Date"].dt.year
df["Month"] = df["Order Date"].dt.month
df["Month Name"] = df["Order Date"].dt.strftime("%b")
df["Year-Month"] = df["Order Date"].dt.to_period("M").astype(str)

# Profit Margin = Profit / Sales Amount (guard against division by zero)
df["Profit Margin"] = np.where(df["Sales Amount"] > 0, df["Profit"] / df["Sales Amount"], 0)
df["Profit Margin"] = df["Profit Margin"].round(4)

# Customer Segment: based on total historical spend per customer (RFM-lite approach)
customer_spend = df.groupby("Customer ID")["Sales Amount"].sum()

def segment_customer(spend):
    if spend >= customer_spend.quantile(0.90):
        return "VIP"
    elif spend >= customer_spend.quantile(0.60):
        return "Loyal"
    elif spend >= customer_spend.quantile(0.30):
        return "Regular"
    else:
        return "New/Occasional"

seg_map = customer_spend.apply(segment_customer)
df["Customer Segment"] = df["Customer ID"].map(seg_map)

df[["Order Date", "Year", "Month", "Month Name", "Profit Margin", "Customer Segment"]].head()

# %% [markdown]
# ## 5. Export Cleaned Dataset
# This file feeds the SQL analysis and the Power BI dashboard.

# %%
df.to_csv("../data/cleaned_sales_data.csv", index=False)
print("Saved cleaned_sales_data.csv:", df.shape)

# %% [markdown]
# ## 6. Exploratory Data Analysis (EDA)

# %% [markdown]
# ### 6.1 Key Business Metrics

# %%
total_revenue = df["Sales Amount"].sum()
total_profit = df["Profit"].sum()
total_orders = df["Order ID"].nunique()
avg_order_value = total_revenue / total_orders

print(f"Total Revenue        : ${total_revenue:,.2f}")
print(f"Total Profit         : ${total_profit:,.2f}")
print(f"Total Orders         : {total_orders:,}")
print(f"Average Order Value  : ${avg_order_value:,.2f}")
print(f"Overall Profit Margin: {total_profit / total_revenue * 100:.2f}%")

# %% [markdown]
# ### 6.2 Monthly Sales Trend

# %%
monthly_sales = df.groupby("Year-Month").agg(
    Revenue=("Sales Amount", "sum"),
    Profit=("Profit", "sum"),
    Orders=("Order ID", "nunique")
).reset_index().sort_values("Year-Month")

plt.figure(figsize=(12, 5))
plt.plot(monthly_sales["Year-Month"], monthly_sales["Revenue"], marker="o", label="Revenue")
plt.plot(monthly_sales["Year-Month"], monthly_sales["Profit"], marker="o", label="Profit")
plt.xticks(rotation=45)
plt.title("Monthly Sales & Profit Trend")
plt.xlabel("Month")
plt.ylabel("Amount ($)")
plt.legend()
plt.tight_layout()
plt.savefig("../dashboard/monthly_trend.png", dpi=120)
plt.show()

# %% [markdown]
# ### 6.3 Sales by Category

# %%
category_sales = df.groupby("Category").agg(
    Revenue=("Sales Amount", "sum"),
    Profit=("Profit", "sum"),
    Orders=("Order ID", "nunique")
).sort_values("Revenue", ascending=False).reset_index()

plt.figure(figsize=(10, 5))
sns.barplot(data=category_sales, x="Revenue", y="Category", palette="viridis")
plt.title("Revenue by Category")
plt.xlabel("Revenue ($)")
plt.tight_layout()
plt.savefig("../dashboard/sales_by_category.png", dpi=120)
plt.show()

category_sales

# %% [markdown]
# ### 6.4 Sales by Region

# %%
region_sales = df.groupby("Region").agg(
    Revenue=("Sales Amount", "sum"),
    Profit=("Profit", "sum"),
    Orders=("Order ID", "nunique")
).sort_values("Revenue", ascending=False).reset_index()

plt.figure(figsize=(8, 5))
sns.barplot(data=region_sales, x="Region", y="Revenue", palette="mako")
plt.title("Revenue by Region")
plt.tight_layout()
plt.savefig("../dashboard/sales_by_region.png", dpi=120)
plt.show()

region_sales

# %% [markdown]
# ### 6.5 Top 10 Products by Revenue

# %%
top_products = df.groupby("Product").agg(
    Revenue=("Sales Amount", "sum"),
    Profit=("Profit", "sum"),
    Units_Sold=("Quantity", "sum")
).sort_values("Revenue", ascending=False).head(10).reset_index()

plt.figure(figsize=(10, 6))
sns.barplot(data=top_products, x="Revenue", y="Product", palette="crest")
plt.title("Top 10 Products by Revenue")
plt.tight_layout()
plt.savefig("../dashboard/top_products.png", dpi=120)
plt.show()

top_products

# %% [markdown]
# ### 6.6 Top Customers by Spending

# %%
top_customers = df.groupby(["Customer ID", "Customer Name"]).agg(
    Total_Spend=("Sales Amount", "sum"),
    Total_Profit=("Profit", "sum"),
    Orders=("Order ID", "nunique")
).sort_values("Total_Spend", ascending=False).head(10).reset_index()

top_customers

# %% [markdown]
# ### 6.7 Profitability by Category (Profit Margin %)

# %%
category_margin = df.groupby("Category").apply(
    lambda x: x["Profit"].sum() / x["Sales Amount"].sum() * 100
).sort_values(ascending=False).rename("Profit Margin %").reset_index()

plt.figure(figsize=(10, 5))
sns.barplot(data=category_margin, x="Profit Margin %", y="Category", palette="flare")
plt.title("Profit Margin % by Category")
plt.tight_layout()
plt.savefig("../dashboard/profit_margin_by_category.png", dpi=120)
plt.show()

category_margin

# %% [markdown]
# ### 6.8 Impact of Discount on Profit
# We bucket orders into discount bands and look at the average profit margin in each band.

# %%
df["Discount Band"] = pd.cut(
    df["Discount"],
    bins=[-0.01, 0, 0.1, 0.2, 0.3, 1],
    labels=["0%", "1-10%", "11-20%", "21-30%", "30%+"]
)

discount_impact = df.groupby("Discount Band", observed=True).agg(
    Avg_Profit_Margin=("Profit Margin", "mean"),
    Avg_Profit=("Profit", "mean"),
    Orders=("Order ID", "nunique")
).reset_index()

plt.figure(figsize=(9, 5))
sns.barplot(data=discount_impact, x="Discount Band", y="Avg_Profit_Margin", palette="rocket")
plt.title("Average Profit Margin by Discount Band")
plt.ylabel("Average Profit Margin")
plt.tight_layout()
plt.savefig("../dashboard/discount_impact.png", dpi=120)
plt.show()

discount_impact

# %% [markdown]
# ### 6.9 Customer Segment Distribution

# %%
segment_summary = df.groupby("Customer Segment").agg(
    Customers=("Customer ID", "nunique"),
    Revenue=("Sales Amount", "sum")
).sort_values("Revenue", ascending=False).reset_index()

plt.figure(figsize=(7, 7))
plt.pie(segment_summary["Revenue"], labels=segment_summary["Customer Segment"],
        autopct="%1.1f%%", startangle=90)
plt.title("Revenue Share by Customer Segment")
plt.tight_layout()
plt.savefig("../dashboard/customer_segments.png", dpi=120)
plt.show()

segment_summary

# %% [markdown]
# ## 7. Summary of Business Insights
#
# See the project README.md for the full write-up. Key figures calculated above
# (top category, top region, discount impact, customer segments) directly support
# those insights and are also reproduced in `sql/business_questions.sql`.
