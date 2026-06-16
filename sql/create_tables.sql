-- Schema for the retail sales analytics database.
-- Compatible with SQLite (used by load_to_database.py) and portable to
-- most other RDBMS with minor type adjustments.

DROP TABLE IF EXISTS sales_transactions;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS stores;

CREATE TABLE stores (
    store_id     TEXT PRIMARY KEY,
    store_name   TEXT NOT NULL,
    city         TEXT NOT NULL,
    province     TEXT NOT NULL,
    region       TEXT NOT NULL
);

CREATE TABLE customers (
    customer_id   TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    gender        TEXT,
    age_group     TEXT,
    city          TEXT,
    loyalty_tier  TEXT,
    signup_date   TEXT NOT NULL
);

CREATE TABLE products (
    product_id    TEXT PRIMARY KEY,
    product_name  TEXT NOT NULL,
    category      TEXT NOT NULL,
    sub_category  TEXT,
    unit_price    REAL NOT NULL CHECK (unit_price >= 0),
    supplier      TEXT
);

CREATE TABLE sales_transactions (
    transaction_id   TEXT PRIMARY KEY,
    transaction_date TEXT NOT NULL,
    customer_id      TEXT NOT NULL,
    product_id       TEXT NOT NULL,
    store_id         TEXT NOT NULL,
    quantity         INTEGER NOT NULL CHECK (quantity > 0),
    unit_price       REAL NOT NULL CHECK (unit_price >= 0),
    discount         REAL NOT NULL DEFAULT 0 CHECK (discount >= 0 AND discount <= 1),
    total_amount     REAL NOT NULL CHECK (total_amount >= 0),
    payment_method   TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    FOREIGN KEY (product_id)  REFERENCES products (product_id),
    FOREIGN KEY (store_id)    REFERENCES stores (store_id)
);

CREATE TABLE inventory (
    inventory_id     TEXT PRIMARY KEY,
    product_id       TEXT NOT NULL,
    store_id         TEXT NOT NULL,
    stock_on_hand    INTEGER NOT NULL CHECK (stock_on_hand >= 0),
    reorder_level    INTEGER NOT NULL CHECK (reorder_level >= 0),
    last_restock_date TEXT,
    FOREIGN KEY (product_id) REFERENCES products (product_id),
    FOREIGN KEY (store_id)   REFERENCES stores (store_id)
);

CREATE INDEX idx_txn_date ON sales_transactions (transaction_date);
CREATE INDEX idx_txn_customer ON sales_transactions (customer_id);
CREATE INDEX idx_txn_product ON sales_transactions (product_id);
CREATE INDEX idx_txn_store ON sales_transactions (store_id);
CREATE INDEX idx_inventory_product ON inventory (product_id);
CREATE INDEX idx_inventory_store ON inventory (store_id);
