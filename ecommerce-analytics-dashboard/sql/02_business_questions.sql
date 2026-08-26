-- =====================================================================
-- 02_business_questions.sql
-- Business-question SQL queries for the E-Commerce Sales & Customer
-- Analytics project. Run against the `sales_data` table created in
-- 01_schema.sql (loaded from data/cleaned_sales_data.csv).
-- Tested on SQLite / PostgreSQL / MySQL syntax (standard ANSI SQL).
-- =====================================================================


-- -----------------------------------------------------------------------
-- Q1. Which category generates the highest revenue?
-- -----------------------------------------------------------------------
SELECT
    category,
    ROUND(SUM(sales_amount), 2)                          AS total_revenue,
    ROUND(SUM(profit), 2)                                AS total_profit,
    ROUND(SUM(profit) * 100.0 / SUM(sales_amount), 2)    AS profit_margin_pct
FROM sales_data
GROUP BY category
ORDER BY total_revenue DESC;
-- -> Electronics leads on revenue; see README for exact figures.


-- -----------------------------------------------------------------------
-- Q2. Which region has the highest profit?
-- -----------------------------------------------------------------------
SELECT
    region,
    ROUND(SUM(sales_amount), 2)  AS total_revenue,
    ROUND(SUM(profit), 2)        AS total_profit,
    COUNT(DISTINCT order_id)     AS total_orders
FROM sales_data
GROUP BY region
ORDER BY total_profit DESC;
-- -> West region generates the highest total profit.


-- -----------------------------------------------------------------------
-- Q3. Who are the top 10 customers by spending?
-- -----------------------------------------------------------------------
SELECT
    customer_id,
    customer_name,
    ROUND(SUM(sales_amount), 2)  AS total_spend,
    ROUND(SUM(profit), 2)        AS total_profit,
    COUNT(DISTINCT order_id)     AS total_orders
FROM sales_data
GROUP BY customer_id, customer_name
ORDER BY total_spend DESC
LIMIT 10;


-- -----------------------------------------------------------------------
-- Q4. What are the monthly revenue trends?
-- -----------------------------------------------------------------------
SELECT
    year_month,
    ROUND(SUM(sales_amount), 2)   AS monthly_revenue,
    ROUND(SUM(profit), 2)         AS monthly_profit,
    COUNT(DISTINCT order_id)      AS monthly_orders
FROM sales_data
GROUP BY year_month
ORDER BY year_month;


-- -----------------------------------------------------------------------
-- Q5. Which products have high sales but low profit?
-- (Flags products in the top half of revenue but bottom half of margin —
--  i.e. "high volume, low profitability" products worth investigating.)
-- -----------------------------------------------------------------------
WITH product_stats AS (
    SELECT
        product,
        SUM(sales_amount)                                  AS total_revenue,
        SUM(profit)                                         AS total_profit,
        SUM(profit) * 1.0 / NULLIF(SUM(sales_amount), 0)    AS profit_margin
    FROM sales_data
    GROUP BY product
),
ranked AS (
    SELECT
        *,
        NTILE(2) OVER (ORDER BY total_revenue DESC) AS revenue_half,
        NTILE(2) OVER (ORDER BY profit_margin ASC)  AS margin_half
    FROM product_stats
)
SELECT
    product,
    ROUND(total_revenue, 2)  AS total_revenue,
    ROUND(total_profit, 2)   AS total_profit,
    ROUND(profit_margin * 100, 2) AS profit_margin_pct
FROM ranked
WHERE revenue_half = 1   -- top 50% by revenue
  AND margin_half = 1    -- bottom 50% by profit margin
ORDER BY total_revenue DESC;


-- -----------------------------------------------------------------------
-- Q6. How does discount percentage affect profitability?
-- -----------------------------------------------------------------------
SELECT
    CASE
        WHEN discount = 0 THEN '0%'
        WHEN discount <= 0.10 THEN '1-10%'
        WHEN discount <= 0.20 THEN '11-20%'
        WHEN discount <= 0.30 THEN '21-30%'
        ELSE '30%+'
    END AS discount_band,
    COUNT(DISTINCT order_id)               AS total_orders,
    ROUND(AVG(profit_margin) * 100, 2)     AS avg_profit_margin_pct,
    ROUND(AVG(profit), 2)                  AS avg_profit_per_order
FROM sales_data
GROUP BY discount_band
ORDER BY discount_band;
-- -> Profit margin consistently falls as the discount band increases,
--    confirming discounts erode profitability faster than they add volume.


-- -----------------------------------------------------------------------
-- BONUS Q7. Total Revenue, Profit, Orders and Average Order Value (KPI query)
-- -----------------------------------------------------------------------
SELECT
    ROUND(SUM(sales_amount), 2)                              AS total_revenue,
    ROUND(SUM(profit), 2)                                    AS total_profit,
    COUNT(DISTINCT order_id)                                 AS total_orders,
    ROUND(SUM(sales_amount) / COUNT(DISTINCT order_id), 2)   AS avg_order_value
FROM sales_data;


-- -----------------------------------------------------------------------
-- BONUS Q8. Revenue contribution by Customer Segment
-- -----------------------------------------------------------------------
SELECT
    customer_segment,
    COUNT(DISTINCT customer_id)                         AS num_customers,
    ROUND(SUM(sales_amount), 2)                         AS total_revenue,
    ROUND(SUM(sales_amount) * 100.0 /
        (SELECT SUM(sales_amount) FROM sales_data), 2)  AS pct_of_total_revenue
FROM sales_data
GROUP BY customer_segment
ORDER BY total_revenue DESC;
