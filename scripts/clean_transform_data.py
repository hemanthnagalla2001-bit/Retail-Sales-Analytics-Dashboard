"""Clean and standardize the raw retail datasets.

Reads from data/raw/ and writes normalized versions to data/processed/:
    - trims whitespace and normalizes text casing
    - parses and standardizes date columns to ISO format (YYYY-MM-DD)
    - removes duplicate primary keys
    - drops rows that fail basic sanity checks (negative quantity/price, etc.)
    - recomputes total_amount from quantity, unit_price and discount so the
      figure is always internally consistent
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.config import RAW_FILES, PROCESSED_FILES
from scripts.logging_setup import get_logger

logger = get_logger(__name__)


def _strip_strings(df: pd.DataFrame) -> pd.DataFrame:
    str_cols = df.select_dtypes(include="object").columns
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()
    return df


def clean_stores(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset="store_id")
    return df


def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset="product_id")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df = df.dropna(subset=["unit_price"])
    df = df[df["unit_price"] >= 0]
    return df


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset="customer_id")
    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df = df.dropna(subset=["signup_date", "customer_id"])
    return df


def clean_inventory(df: pd.DataFrame) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset="inventory_id")
    df["stock_on_hand"] = pd.to_numeric(df["stock_on_hand"], errors="coerce")
    df["reorder_level"] = pd.to_numeric(df["reorder_level"], errors="coerce")
    df["last_restock_date"] = pd.to_datetime(df["last_restock_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df = df.dropna(subset=["stock_on_hand", "reorder_level"])
    df = df[(df["stock_on_hand"] >= 0) & (df["reorder_level"] >= 0)]
    df["stock_on_hand"] = df["stock_on_hand"].astype(int)
    df["reorder_level"] = df["reorder_level"].astype(int)
    return df


def clean_sales_transactions(df: pd.DataFrame, valid_customers: set, valid_products: set,
                              valid_stores: set) -> pd.DataFrame:
    df = _strip_strings(df.copy())
    df = df.drop_duplicates(subset="transaction_id")

    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    for col in ("quantity", "unit_price", "discount", "total_amount"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    before = len(df)
    df = df.dropna(subset=["transaction_date", "customer_id", "product_id", "store_id",
                            "quantity", "unit_price", "discount", "total_amount"])

    df = df[df["customer_id"].isin(valid_customers)]
    df = df[df["product_id"].isin(valid_products)]
    df = df[df["store_id"].isin(valid_stores)]

    df = df[(df["quantity"] > 0) & (df["unit_price"] >= 0)]
    df["discount"] = df["discount"].clip(lower=0, upper=1)

    # Recompute total_amount so it always reflects quantity * price * (1 - discount).
    df["total_amount"] = (df["quantity"] * df["unit_price"] * (1 - df["discount"])).round(2)

    after = len(df)
    if after < before:
        logger.warning("Dropped %d invalid/orphaned transaction rows during cleaning", before - after)

    return df.reset_index(drop=True)


def main():
    logger.info("Loading raw datasets...")
    raw_stores = pd.read_csv(RAW_FILES["stores"])
    raw_products = pd.read_csv(RAW_FILES["products"])
    raw_customers = pd.read_csv(RAW_FILES["customers"])
    raw_inventory = pd.read_csv(RAW_FILES["inventory"])
    raw_transactions = pd.read_csv(RAW_FILES["sales_transactions"])

    logger.info("Cleaning reference tables...")
    stores = clean_stores(raw_stores)
    products = clean_products(raw_products)
    customers = clean_customers(raw_customers)
    inventory = clean_inventory(raw_inventory)

    logger.info("Cleaning sales transactions...")
    transactions = clean_sales_transactions(
        raw_transactions,
        valid_customers=set(customers["customer_id"]),
        valid_products=set(products["product_id"]),
        valid_stores=set(stores["store_id"]),
    )

    stores.to_csv(PROCESSED_FILES["stores"], index=False)
    products.to_csv(PROCESSED_FILES["products"], index=False)
    customers.to_csv(PROCESSED_FILES["customers"], index=False)
    inventory.to_csv(PROCESSED_FILES["inventory"], index=False)
    transactions.to_csv(PROCESSED_FILES["sales_transactions"], index=False)

    logger.info("Cleaned data written to data/processed/ (%d stores, %d products, %d customers, "
                "%d inventory rows, %d transactions)",
                len(stores), len(products), len(customers), len(inventory), len(transactions))


if __name__ == "__main__":
    main()
