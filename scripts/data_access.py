"""Helpers for loading the core tables out of the SQLite database as
pandas DataFrames. Falls back to the processed CSVs if the database has not
been built yet, so reporting scripts can still run standalone.
"""
import os
import sqlite3

import pandas as pd

from scripts.config import DB_PATH, PROCESSED_FILES

TABLES = ["stores", "products", "customers", "inventory", "sales_transactions"]


def load_all_tables() -> dict:
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        try:
            return {table: pd.read_sql_query(f"SELECT * FROM {table}", conn) for table in TABLES}
        finally:
            conn.close()

    return {table: pd.read_csv(PROCESSED_FILES[table]) for table in TABLES}
