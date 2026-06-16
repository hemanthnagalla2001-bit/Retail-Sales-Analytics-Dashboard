"""Shared paths and constants for the retail sales analytics pipeline.

All paths are resolved relative to the project root so the pipeline can run
on any machine without modification.
"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(BASE_DIR, "data")
DATA_RAW_DIR = os.path.join(DATA_DIR, "raw")
DATA_PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
DATA_SAMPLE_DIR = os.path.join(DATA_DIR, "sample")

SQL_DIR = os.path.join(BASE_DIR, "sql")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
EXCEL_DIR = os.path.join(BASE_DIR, "excel")
POWERBI_DIR = os.path.join(BASE_DIR, "powerbi")

DB_PATH = os.path.join(DATA_PROCESSED_DIR, "retail_sales.db")

RAW_FILES = {
    "customers": os.path.join(DATA_RAW_DIR, "customers.csv"),
    "products": os.path.join(DATA_RAW_DIR, "products.csv"),
    "sales_transactions": os.path.join(DATA_RAW_DIR, "sales_transactions.csv"),
    "inventory": os.path.join(DATA_RAW_DIR, "inventory.csv"),
    "stores": os.path.join(DATA_RAW_DIR, "stores.csv"),
}

PROCESSED_FILES = {
    "customers": os.path.join(DATA_PROCESSED_DIR, "customers_clean.csv"),
    "products": os.path.join(DATA_PROCESSED_DIR, "products_clean.csv"),
    "sales_transactions": os.path.join(DATA_PROCESSED_DIR, "sales_transactions_clean.csv"),
    "inventory": os.path.join(DATA_PROCESSED_DIR, "inventory_clean.csv"),
    "stores": os.path.join(DATA_PROCESSED_DIR, "stores_clean.csv"),
}

RANDOM_SEED = 42

# Rolling window (months) used by the moving-average forecast model.
FORECAST_WINDOW = 3
FORECAST_HORIZON = 3

# Segmentation thresholds, documented in README under "Customer segmentation logic".
NEW_CUSTOMER_DAYS = 60
AT_RISK_DAYS = 120
DISCOUNT_SHOPPER_THRESHOLD = 0.15

for _path in (DATA_RAW_DIR, DATA_PROCESSED_DIR, DATA_SAMPLE_DIR, REPORTS_DIR, EXCEL_DIR, POWERBI_DIR):
    os.makedirs(_path, exist_ok=True)
