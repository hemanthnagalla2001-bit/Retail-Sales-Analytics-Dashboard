"""Validate the cleaned datasets in data/processed/ before they are loaded
into the database.

Exits with a non-zero status if any critical validation rule fails, so the
pipeline (and CI, if added later) can stop early on bad data.
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.config import PROCESSED_FILES
from scripts.logging_setup import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    pass


def _require_columns(df: pd.DataFrame, columns: list, table: str):
    missing = set(columns) - set(df.columns)
    if missing:
        raise ValidationError(f"{table}: missing required columns {missing}")


def _require_no_nulls(df: pd.DataFrame, columns: list, table: str):
    for col in columns:
        if df[col].isna().any():
            raise ValidationError(f"{table}: column '{col}' contains null values")


def _require_unique(df: pd.DataFrame, column: str, table: str):
    if df[column].duplicated().any():
        raise ValidationError(f"{table}: column '{column}' contains duplicate values")


def validate_stores(df: pd.DataFrame):
    _require_columns(df, ["store_id", "store_name", "city", "province", "region"], "stores")
    _require_no_nulls(df, ["store_id", "store_name", "region"], "stores")
    _require_unique(df, "store_id", "stores")


def validate_products(df: pd.DataFrame):
    _require_columns(df, ["product_id", "product_name", "category", "sub_category",
                           "unit_price", "supplier"], "products")
    _require_no_nulls(df, ["product_id", "product_name", "category", "unit_price"], "products")
    _require_unique(df, "product_id", "products")
    if (df["unit_price"] < 0).any():
        raise ValidationError("products: unit_price contains negative values")


def validate_customers(df: pd.DataFrame):
    _require_columns(df, ["customer_id", "customer_name", "gender", "age_group", "city",
                           "loyalty_tier", "signup_date"], "customers")
    _require_no_nulls(df, ["customer_id", "customer_name", "signup_date"], "customers")
    _require_unique(df, "customer_id", "customers")


def validate_inventory(df: pd.DataFrame, valid_products: set, valid_stores: set):
    _require_columns(df, ["inventory_id", "product_id", "store_id", "stock_on_hand",
                           "reorder_level", "last_restock_date"], "inventory")
    _require_no_nulls(df, ["inventory_id", "product_id", "store_id", "stock_on_hand",
                            "reorder_level"], "inventory")
    _require_unique(df, "inventory_id", "inventory")
    if (df["stock_on_hand"] < 0).any() or (df["reorder_level"] < 0).any():
        raise ValidationError("inventory: stock_on_hand/reorder_level contains negative values")
    orphan_products = set(df["product_id"]) - valid_products
    orphan_stores = set(df["store_id"]) - valid_stores
    if orphan_products:
        raise ValidationError(f"inventory: references unknown product_id(s): {sorted(orphan_products)[:5]}")
    if orphan_stores:
        raise ValidationError(f"inventory: references unknown store_id(s): {sorted(orphan_stores)[:5]}")


def validate_transactions(df: pd.DataFrame, valid_customers: set, valid_products: set, valid_stores: set):
    _require_columns(df, ["transaction_id", "transaction_date", "customer_id", "product_id",
                           "store_id", "quantity", "unit_price", "discount", "total_amount",
                           "payment_method"], "sales_transactions")
    _require_no_nulls(df, ["transaction_id", "transaction_date", "customer_id", "product_id",
                            "store_id", "quantity", "unit_price", "total_amount"], "sales_transactions")
    _require_unique(df, "transaction_id", "sales_transactions")

    if (df["quantity"] <= 0).any():
        raise ValidationError("sales_transactions: quantity must be positive")
    if (df["unit_price"] < 0).any():
        raise ValidationError("sales_transactions: unit_price contains negative values")
    if (df["discount"] < 0).any() or (df["discount"] > 1).any():
        raise ValidationError("sales_transactions: discount must be between 0 and 1")
    if (df["total_amount"] < 0).any():
        raise ValidationError("sales_transactions: total_amount contains negative values")

    expected_total = (df["quantity"] * df["unit_price"] * (1 - df["discount"])).round(2)
    mismatch = (df["total_amount"].round(2) - expected_total).abs() > 0.01
    if mismatch.any():
        raise ValidationError(f"sales_transactions: {mismatch.sum()} rows have inconsistent total_amount")

    orphan_customers = set(df["customer_id"]) - valid_customers
    orphan_products = set(df["product_id"]) - valid_products
    orphan_stores = set(df["store_id"]) - valid_stores
    if orphan_customers:
        raise ValidationError(f"sales_transactions: unknown customer_id(s): {sorted(orphan_customers)[:5]}")
    if orphan_products:
        raise ValidationError(f"sales_transactions: unknown product_id(s): {sorted(orphan_products)[:5]}")
    if orphan_stores:
        raise ValidationError(f"sales_transactions: unknown store_id(s): {sorted(orphan_stores)[:5]}")

    parsed_dates = pd.to_datetime(df["transaction_date"], errors="coerce")
    if parsed_dates.isna().any():
        raise ValidationError("sales_transactions: transaction_date contains unparsable dates")


def main():
    logger.info("Loading processed datasets for validation...")
    stores = pd.read_csv(PROCESSED_FILES["stores"])
    products = pd.read_csv(PROCESSED_FILES["products"])
    customers = pd.read_csv(PROCESSED_FILES["customers"])
    inventory = pd.read_csv(PROCESSED_FILES["inventory"])
    transactions = pd.read_csv(PROCESSED_FILES["sales_transactions"])

    checks = [
        ("stores", lambda: validate_stores(stores)),
        ("products", lambda: validate_products(products)),
        ("customers", lambda: validate_customers(customers)),
        ("inventory", lambda: validate_inventory(
            inventory, set(products["product_id"]), set(stores["store_id"]))),
        ("sales_transactions", lambda: validate_transactions(
            transactions, set(customers["customer_id"]), set(products["product_id"]), set(stores["store_id"]))),
    ]

    failures = []
    for name, check in checks:
        try:
            check()
            logger.info("PASS: %s", name)
        except ValidationError as exc:
            logger.error("FAIL: %s -> %s", name, exc)
            failures.append(name)

    if failures:
        logger.error("Validation failed for: %s", ", ".join(failures))
        sys.exit(1)

    logger.info("All datasets passed validation.")


if __name__ == "__main__":
    main()
