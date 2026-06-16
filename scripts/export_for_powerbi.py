"""Export flattened, Power-BI-friendly CSV extracts to the powerbi/ folder.

Power BI works best against star-schema-shaped flat tables rather than a
live SQLite connection, so this script materializes the same five core
tables plus a pre-aggregated monthly sales summary table.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts import analytics
from scripts.config import POWERBI_DIR
from scripts.data_access import load_all_tables
from scripts.logging_setup import get_logger

logger = get_logger(__name__)


def main():
    logger.info("Loading tables...")
    tables = load_all_tables()
    transactions = tables["sales_transactions"]

    exports = {
        "sample-customers.csv": tables["customers"],
        "sample-products.csv": tables["products"],
        "sample-sales-transactions.csv": transactions,
        "sample-inventory.csv": tables["inventory"],
        "sample-stores.csv": tables["stores"],
    }

    logger.info("Building pre-aggregated monthly sales summary...")
    monthly = analytics.monthly_revenue(transactions)
    exports["sample-sales-summary.csv"] = monthly

    for filename, df in exports.items():
        path = os.path.join(POWERBI_DIR, filename)
        df.to_csv(path, index=False)
        logger.info("Wrote %s (%d rows)", filename, len(df))

    logger.info("Power BI export complete. Files are in %s", POWERBI_DIR)


if __name__ == "__main__":
    main()
