-- =====================================================================
-- 01_schema.sql
-- Creates the sales_data table used by all business-question queries.
-- Works on MySQL / PostgreSQL / SQLite (minor type tweaks noted below).
-- =====================================================================

DROP TABLE IF EXISTS sales_data;

CREATE TABLE sales_data (
    order_id            VARCHAR(20),
    order_date          DATE,
    customer_id         VARCHAR(20),
    customer_name       VARCHAR(100),
    product             VARCHAR(150),
    category            VARCHAR(50),
    region              VARCHAR(50),
    sales_amount        DECIMAL(12, 2),
    quantity            INT,
    profit              DECIMAL(12, 2),
    discount            DECIMAL(5, 2),
    year                INT,
    month               INT,
    month_name          VARCHAR(10),
    year_month          VARCHAR(10),
    profit_margin       DECIMAL(6, 4),
    customer_segment    VARCHAR(20)
);

-- -----------------------------------------------------------------------
-- Load the cleaned CSV produced by the Python notebook
-- (data/cleaned_sales_data.csv)
-- -----------------------------------------------------------------------

-- PostgreSQL:
-- COPY sales_data FROM '/absolute/path/to/data/cleaned_sales_data.csv'
--     DELIMITER ',' CSV HEADER;

-- MySQL:
-- LOAD DATA LOCAL INFILE '/absolute/path/to/data/cleaned_sales_data.csv'
--     INTO TABLE sales_data
--     FIELDS TERMINATED BY ',' ENCLOSED BY '"'
--     LINES TERMINATED BY '\n'
--     IGNORE 1 ROWS;

-- SQLite (via CLI):
-- sqlite3 ecommerce.db
-- .mode csv
-- .import --skip 1 data/cleaned_sales_data.csv sales_data

-- Or simply load the CSV with pandas.to_sql() — see notebooks/ for an example:
--   df.to_sql('sales_data', engine, if_exists='replace', index=False)
