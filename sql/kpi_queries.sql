-- Standalone KPI queries for the retail sales database.
-- Run against data/processed/retail_sales.db (SQLite) after load_to_database.py.

-- 1. Total revenue and transactions
SELECT
    ROUND(SUM(total_amount), 2) AS total_revenue,
    COUNT(*)                    AS total_transactions,
    SUM(quantity)                AS total_units_sold,
    ROUND(AVG(total_amount), 2) AS average_order_value
FROM sales_transactions;

-- 2. Monthly revenue trend
SELECT
    strftime('%Y-%m', transaction_date) AS month,
    ROUND(SUM(total_amount), 2)         AS revenue,
    COUNT(*)                            AS transactions
FROM sales_transactions
GROUP BY month
ORDER BY month;

-- 3. Top 10 products by revenue
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(s.quantity)             AS units_sold,
    ROUND(SUM(s.total_amount), 2) AS revenue
FROM sales_transactions s
JOIN products p ON p.product_id = s.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY revenue DESC
LIMIT 10;

-- 4. Revenue by category
SELECT
    p.category,
    ROUND(SUM(s.total_amount), 2) AS revenue,
    SUM(s.quantity)               AS units_sold
FROM sales_transactions s
JOIN products p ON p.product_id = s.product_id
GROUP BY p.category
ORDER BY revenue DESC;

-- 5. Revenue by region
SELECT
    st.region,
    ROUND(SUM(s.total_amount), 2) AS revenue,
    COUNT(*)                      AS transactions
FROM sales_transactions s
JOIN stores st ON st.store_id = s.store_id
GROUP BY st.region
ORDER BY revenue DESC;

-- 6. Customer purchase frequency (orders per customer)
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(*)                      AS order_count,
    ROUND(SUM(s.total_amount), 2) AS total_spent
FROM sales_transactions s
JOIN customers c ON c.customer_id = s.customer_id
GROUP BY c.customer_id, c.customer_name
ORDER BY order_count DESC;

-- 7. Low stock products (below reorder level)
SELECT
    i.product_id,
    p.product_name,
    i.store_id,
    i.stock_on_hand,
    i.reorder_level
FROM inventory i
JOIN products p ON p.product_id = i.product_id
WHERE i.stock_on_hand <= i.reorder_level
ORDER BY (i.reorder_level - i.stock_on_hand) DESC;

-- 8. Average order value by store
SELECT
    st.store_id,
    st.store_name,
    ROUND(AVG(s.total_amount), 2) AS average_order_value,
    COUNT(*)                      AS transactions
FROM sales_transactions s
JOIN stores st ON st.store_id = s.store_id
GROUP BY st.store_id, st.store_name
ORDER BY average_order_value DESC;
