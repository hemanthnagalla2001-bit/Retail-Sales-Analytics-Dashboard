-- Reusable views built on top of the core schema (create_tables.sql).
-- These back the reporting layer (Excel export, Power BI, Flask dashboard)
-- so the same business logic does not need to be re-derived in every query.

DROP VIEW IF EXISTS vw_monthly_revenue;
DROP VIEW IF EXISTS vw_product_performance;
DROP VIEW IF EXISTS vw_customer_summary;
DROP VIEW IF EXISTS vw_regional_sales;
DROP VIEW IF EXISTS vw_low_stock;

CREATE VIEW vw_monthly_revenue AS
SELECT
    strftime('%Y-%m', transaction_date) AS month,
    ROUND(SUM(total_amount), 2)         AS revenue,
    COUNT(*)                            AS transactions,
    SUM(quantity)                       AS units_sold
FROM sales_transactions
GROUP BY month;

CREATE VIEW vw_product_performance AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    SUM(s.quantity)               AS units_sold,
    ROUND(SUM(s.total_amount), 2) AS revenue,
    COUNT(DISTINCT s.transaction_id) AS order_count
FROM sales_transactions s
JOIN products p ON p.product_id = s.product_id
GROUP BY p.product_id, p.product_name, p.category, p.sub_category;

CREATE VIEW vw_customer_summary AS
SELECT
    c.customer_id,
    c.customer_name,
    c.signup_date,
    c.loyalty_tier,
    COUNT(s.transaction_id)        AS order_count,
    ROUND(SUM(s.total_amount), 2)  AS total_spent,
    ROUND(AVG(s.discount), 3)      AS avg_discount,
    MAX(s.transaction_date)        AS last_purchase_date
FROM customers c
LEFT JOIN sales_transactions s ON s.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name, c.signup_date, c.loyalty_tier;

CREATE VIEW vw_regional_sales AS
SELECT
    st.region,
    st.store_id,
    st.store_name,
    ROUND(SUM(s.total_amount), 2) AS revenue,
    COUNT(*)                      AS transactions
FROM sales_transactions s
JOIN stores st ON st.store_id = s.store_id
GROUP BY st.region, st.store_id, st.store_name;

CREATE VIEW vw_low_stock AS
SELECT
    i.inventory_id,
    i.product_id,
    p.product_name,
    i.store_id,
    i.stock_on_hand,
    i.reorder_level,
    (i.reorder_level - i.stock_on_hand) AS units_below_reorder
FROM inventory i
JOIN products p ON p.product_id = i.product_id
WHERE i.stock_on_hand <= i.reorder_level;
