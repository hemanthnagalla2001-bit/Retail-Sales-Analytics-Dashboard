"""Load the cleaned CSV datasets into a local SQLite database.

Rebuilds the schema from sql/create_tables.sql, bulk-loads the processed
CSVs, then creates the reporting views from sql/reporting_views.sql.
"""
import os
import sqlite3
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.config import DB_PATH, PROCESSED_FILES, SQL_DIR
from scripts.logging_setup import get_logger

logger = get_logger(__name__)

TABLE_ORDER = ["stores", "products", "customers", "inventory", "sales_transactions"]


def _run_sql_file(conn: sqlite3.Connection, path: str):
    with open(path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())


def main():
    logger.info("Building database at %s", DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    try:
        logger.info("Creating schema from create_tables.sql...")
        _run_sql_file(conn, os.path.join(SQL_DIR, "create_tables.sql"))

        for table in TABLE_ORDER:
            df = pd.read_csv(PROCESSED_FILES[table])
            df.to_sql(table, conn, if_exists="append", index=False)
            logger.info("Loaded %d rows into '%s'", len(df), table)

        logger.info("Creating reporting views from reporting_views.sql...")
        _run_sql_file(conn, os.path.join(SQL_DIR, "reporting_views.sql"))

        conn.commit()
        logger.info("Database load complete.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
