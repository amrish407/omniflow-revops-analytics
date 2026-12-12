-- ====================================================================
-- OmniFlow Analytics Data Warehouse DDL
-- Kimball Star Schema Architecture (Facts & Dimensions)
-- Target Engine: SQLite / PostgreSQL compatible
-- ====================================================================

-- DIMENSION: Date
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER PRIMARY KEY,           -- Format: YYYYMMDD
    calendar_date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR(15) NOT NULL,
    day_of_month INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    day_name VARCHAR(15) NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    is_q4_peak BOOLEAN NOT NULL
);

-- DIMENSION: Customer
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id VARCHAR(50) NOT NULL UNIQUE,
    customer_name VARCHAR(100),
    email VARCHAR(150),
    signup_date DATE,
    signup_year_month VARCHAR(7),
    customer_tier VARCHAR(30),
    region VARCHAR(50),
    acquisition_channel VARCHAR(50)
);

-- DIMENSION: Product
CREATE TABLE IF NOT EXISTS dim_product (
    product_key INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id VARCHAR(50) NOT NULL UNIQUE,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(50) NOT NULL,
    unit_cost DECIMAL(10,2) NOT NULL,
    retail_price DECIMAL(10,2) NOT NULL,
    target_margin_pct DECIMAL(5,2),
    status VARCHAR(20)
);

-- DIMENSION: Sales Channel
CREATE TABLE IF NOT EXISTS dim_channel (
    channel_key INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_name VARCHAR(50) NOT NULL UNIQUE,
    channel_type VARCHAR(30) -- 'Digital Native', 'Physical POS', 'Third-Party Marketplace', 'B2B'
);

-- DIMENSION: Payment Method
CREATE TABLE IF NOT EXISTS dim_payment_method (
    payment_method_key INTEGER PRIMARY KEY AUTOINCREMENT,
    method_name VARCHAR(50) NOT NULL UNIQUE,
    method_category VARCHAR(30) -- 'Digital Wallet', 'Card', 'Alternative', 'Direct Transfer'
);

-- FACT: Orders (Transaction Grain)
CREATE TABLE IF NOT EXISTS fact_orders (
    order_key INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id VARCHAR(50) NOT NULL UNIQUE,
    customer_key INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    order_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
    order_timestamp TIMESTAMP NOT NULL,
    channel_key INTEGER NOT NULL REFERENCES dim_channel(channel_key),
    payment_method_key INTEGER REFERENCES dim_payment_method(payment_method_key),
    subtotal DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) DEFAULT 0.00,
    shipping_fee DECIMAL(10,2) DEFAULT 0.00,
    total_gross_amount DECIMAL(10,2) NOT NULL,
    order_status VARCHAR(30) NOT NULL,
    is_returned BOOLEAN DEFAULT 0,
    refunded_amount DECIMAL(10,2) DEFAULT 0.00
);

-- FACT: Order Items (Line Item Grain)
CREATE TABLE IF NOT EXISTS fact_order_items (
    order_item_key INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id VARCHAR(50) NOT NULL UNIQUE,
    order_key INTEGER NOT NULL REFERENCES fact_orders(order_key),
    product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
    order_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    unit_cost DECIMAL(10,2) NOT NULL,
    line_gross_revenue DECIMAL(10,2) NOT NULL,
    line_total_cost DECIMAL(10,2) NOT NULL,
    line_gross_profit DECIMAL(10,2) NOT NULL
);

-- FACT: Payments (Gateway Event Grain)
CREATE TABLE IF NOT EXISTS fact_payments (
    payment_key INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_id VARCHAR(50) NOT NULL UNIQUE,
    order_key INTEGER NOT NULL REFERENCES fact_orders(order_key),
    payment_method_key INTEGER NOT NULL REFERENCES dim_payment_method(payment_method_key),
    payment_status VARCHAR(30) NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    gateway_fee DECIMAL(10,2) NOT NULL,
    processed_at TIMESTAMP NOT NULL
);

-- PERFORMANCE INDEXES
CREATE INDEX IF NOT EXISTS idx_fact_orders_date ON fact_orders(order_date_key);
CREATE INDEX IF NOT EXISTS idx_fact_orders_customer ON fact_orders(customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_orders_channel ON fact_orders(channel_key);
CREATE INDEX IF NOT EXISTS idx_fact_items_product ON fact_order_items(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_items_order ON fact_order_items(order_key);
CREATE INDEX IF NOT EXISTS idx_fact_payments_order ON fact_payments(order_key);
