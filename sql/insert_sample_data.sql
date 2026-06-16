-- Illustrative sample rows for manual testing of the schema in create_tables.sql.
-- The full dataset (tens of thousands of rows) is loaded from the CSVs in
-- data/processed/ via scripts/load_to_database.py -- this file is just a
-- quick way to sanity-check the schema without running the full pipeline.

INSERT INTO stores (store_id, store_name, city, province, region) VALUES
    ('ST001', 'Downtown Flagship', 'New York', 'New York', 'Northeast'),
    ('ST002', 'Riverside Mall', 'Chicago', 'Illinois', 'Midwest'),
    ('ST003', 'Sunset Plaza', 'Los Angeles', 'California', 'West');

INSERT INTO products (product_id, product_name, category, sub_category, unit_price, supplier) VALUES
    ('P0001', 'Men Apparel Item 1', 'Apparel', 'Men', 84.61, 'Coastal Sourcing Inc'),
    ('P0002', 'Furniture Home Item 2', 'Home & Kitchen', 'Furniture', 422.96, 'Coastal Sourcing Inc'),
    ('P0003', 'Smartphones Electronics Item 3', 'Electronics', 'Smartphones', 699.00, 'Meridian Imports');

INSERT INTO customers (customer_id, customer_name, gender, age_group, city, loyalty_tier, signup_date) VALUES
    ('C00001', 'Joseph Davis', 'Female', '26-35', 'Austin', 'Bronze', '2025-05-09'),
    ('C00002', 'Margaret Brown', 'Female', '18-25', 'Phoenix', 'Silver', '2025-03-09'),
    ('C00003', 'Richard Lee', 'Male', '36-45', 'New York', 'Gold', '2024-11-21');

INSERT INTO sales_transactions
    (transaction_id, transaction_date, customer_id, product_id, store_id, quantity, unit_price, discount, total_amount, payment_method)
VALUES
    ('T0000001', '2025-01-05', 'C00001', 'P0001', 'ST001', 2, 84.61, 0.10, 152.30, 'Credit Card'),
    ('T0000002', '2025-01-20', 'C00002', 'P0002', 'ST002', 1, 422.96, 0.00, 422.96, 'Debit Card'),
    ('T0000003', '2025-02-14', 'C00003', 'P0003', 'ST003', 1, 699.00, 0.05, 664.05, 'Mobile Wallet');

INSERT INTO inventory (inventory_id, product_id, store_id, stock_on_hand, reorder_level, last_restock_date) VALUES
    ('INV00001', 'P0001', 'ST001', 22, 35, '2026-06-11'),
    ('INV00002', 'P0002', 'ST002', 47, 24, '2026-05-08'),
    ('INV00003', 'P0003', 'ST003', 18, 20, '2026-06-01');
