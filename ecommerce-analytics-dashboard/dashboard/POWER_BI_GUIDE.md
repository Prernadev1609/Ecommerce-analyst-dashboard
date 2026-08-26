# Power BI Dashboard — Build Guide

> **Note on file format:** Power BI files (`.pbix`) are a proprietary binary
> format that can only be created/saved by the Power BI Desktop application
> itself — they can't be generated from a script. This guide gives you the
> exact steps, field mappings, and DAX measures to build the dashboard in
> Power BI Desktop in about 15–20 minutes. Static previews of each chart
> (generated from the same cleaned dataset) are included in this folder as
> PNGs so you can see the expected result before you build it.

## Preview images (from the Python EDA)
These were generated in `notebooks/data_cleaning_and_eda.ipynb` from the
same cleaned dataset that powers the dashboard, so the numbers will match:

- `monthly_trend.png` — Monthly Sales & Profit Trend
- `sales_by_category.png` — Revenue by Category
- `sales_by_region.png` — Revenue by Region
- `top_products.png` — Top 10 Products by Revenue
- `profit_margin_by_category.png` — Profit Margin % by Category
- `discount_impact.png` — Discount vs. Profit Margin
- `customer_segments.png` — Revenue Share by Customer Segment

---

## Step 1 — Get the data
1. Open **Power BI Desktop**.
2. `Home → Get Data → Text/CSV`.
3. Select `data/cleaned_sales_data.csv` (the output of the cleaning notebook —
   **not** the raw file).
4. Click **Transform Data** to open Power Query and confirm:
   - `Order Date` is typed as **Date**
   - `Sales Amount`, `Profit`, `Discount`, `Profit Margin` are **Decimal Number**
   - `Quantity`, `Year`, `Month` are **Whole Number**
5. Click **Close & Apply**.

## Step 2 — Build a Date table (recommended)
`Modeling → New Table`:
```
DateTable = CALENDAR(MIN(cleaned_sales_data[Order Date]), MAX(cleaned_sales_data[Order Date]))
```
Mark it as a Date Table (`Table tools → Mark as Date Table`) and relate
`DateTable[Date]` → `cleaned_sales_data[Order Date]` (one-to-many).

## Step 3 — Create DAX measures
`Modeling → New Measure` — add each of these to a new measures table
(create a blank table called `_Measures` to keep things tidy):

```DAX
Total Sales = SUM(cleaned_sales_data[Sales Amount])

Total Profit = SUM(cleaned_sales_data[Profit])

Total Orders = DISTINCTCOUNT(cleaned_sales_data[Order ID])

Average Order Value = DIVIDE([Total Sales], [Total Orders])

Profit Margin % = DIVIDE([Total Profit], [Total Sales])

Total Customers = DISTINCTCOUNT(cleaned_sales_data[Customer ID])

Avg Discount % = AVERAGE(cleaned_sales_data[Discount])

Prior Month Sales =
CALCULATE([Total Sales], DATEADD(DateTable[Date], -1, MONTH))

MoM Sales Growth % =
DIVIDE([Total Sales] - [Prior Month Sales], [Prior Month Sales])
```

## Step 4 — Build the report pages

### Page 1: Executive Overview
| Visual | Type | Fields |
|---|---|---|
| KPI Cards (x4) | Card | `Total Sales`, `Total Profit`, `Total Orders`, `Average Order Value` |
| Monthly Sales Trend | Line chart | Axis: `Year-Month`; Values: `Total Sales`, `Total Profit` |
| Sales by Category | Clustered bar chart | Axis: `Category`; Values: `Total Sales` |
| Profit by Region | Map (bubble) or Bar chart | Location: `Region`; Size/Values: `Total Profit` |
| Top 10 Products | Bar chart | Axis: `Product` (Top N filter = 10 by `Total Sales`); Values: `Total Sales` |
| Customer Segmentation | Donut / Pie chart | Legend: `Customer Segment`; Values: `Total Sales` |

### Page 2: Deep-Dive / Discounts & Profitability
| Visual | Type | Fields |
|---|---|---|
| Discount Band vs Profit Margin | Column chart | Axis: `Discount Band`; Values: `Profit Margin %` |
| Category Profitability | Bar chart | Axis: `Category`; Values: `Profit Margin %` |
| Top Customers Table | Table | `Customer Name`, `Total Sales`, `Total Profit`, `Total Orders` |

### Slicers / Filters (place on every page, or use a Filters pane)
- **Year** — Slicer on `Year` (or sync across pages via `View → Sync Slicers`)
- **Region** — Slicer on `Region`
- **Category** — Slicer on `Category`

## Step 5 — Formatting tips
- Use a consistent color per Category/Region across all visuals
  (`Format → Data colors`) so the eye can track them across charts.
- Set Card visuals to show a "%" or "$" format matching the measure.
- Add a title text box: "E-Commerce Sales & Customer Analytics Dashboard".
- Use `View → Theme` to apply a consistent color theme.

## Step 6 — Publish (optional)
`Home → Publish → Power BI Service` to share online, or export as PDF
(`File → Export → Export to PDF`) for offline sharing.

---

## Field reference (from `cleaned_sales_data.csv`)

| Column | Type | Used for |
|---|---|---|
| Order ID | Text | Distinct count (Total Orders) |
| Order Date | Date | Time-based trend charts, Year/Month slicers |
| Customer ID / Customer Name | Text | Top customers table |
| Product | Text | Top 10 Products chart |
| Category | Text | Sales by Category, Category filter |
| Region | Text | Profit by Region, Region filter |
| Sales Amount | Decimal | Total Sales measure |
| Quantity | Whole number | Units sold |
| Profit | Decimal | Total Profit measure |
| Discount | Decimal | Discount impact analysis |
| Year / Month / Month Name / Year-Month | Whole number / Text | Trend charts, Year filter |
| Profit Margin | Decimal | Profitability visuals |
| Customer Segment | Text | Customer segmentation donut chart |
