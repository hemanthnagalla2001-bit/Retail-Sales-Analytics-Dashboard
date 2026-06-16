"""Compute the core sales, product, customer and inventory KPIs and write
them to reports/ as CSV (tables) and JSON (summary figures).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts import analytics
from scripts.config import REPORTS_DIR
from scripts.data_access import load_all_tables
from scripts.logging_setup import get_logger

logger = get_logger(__name__)


def main():
    logger.info("Loading tables...")
    tables = load_all_tables()
    transactions = tables["sales_transactions"]
    products = tables["products"]
    customers = tables["customers"]
    stores = tables["stores"]
    inventory = tables["inventory"]

    logger.info("Computing sales summary...")
    summary = analytics.sales_summary(transactions)
    with open(os.path.join(REPORTS_DIR, "sales_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logger.info("Computing monthly revenue trend...")
    monthly = analytics.monthly_revenue(transactions)
    monthly.to_csv(os.path.join(REPORTS_DIR, "monthly_revenue.csv"), index=False)

    logger.info("Computing top products...")
    top_rev = analytics.top_products(transactions, products, n=10, by="revenue")
    top_rev.to_csv(os.path.join(REPORTS_DIR, "top_products_by_revenue.csv"), index=False)
    top_units = analytics.top_products(transactions, products, n=10, by="units_sold")
    top_units.to_csv(os.path.join(REPORTS_DIR, "top_products_by_units.csv"), index=False)

    logger.info("Computing revenue by category and region...")
    analytics.revenue_by_category(transactions, products).to_csv(
        os.path.join(REPORTS_DIR, "revenue_by_category.csv"), index=False)
    analytics.revenue_by_region(transactions, stores).to_csv(
        os.path.join(REPORTS_DIR, "revenue_by_region.csv"), index=False)

    logger.info("Computing customer purchase frequency and lifetime value...")
    analytics.customer_purchase_frequency(transactions, customers).to_csv(
        os.path.join(REPORTS_DIR, "customer_purchase_frequency.csv"), index=False)
    analytics.customer_lifetime_value(transactions, customers).to_csv(
        os.path.join(REPORTS_DIR, "customer_lifetime_value.csv"), index=False)

    logger.info("Computing customer segments...")
    segments = analytics.customer_segments(transactions, customers)
    segments.to_csv(os.path.join(REPORTS_DIR, "customer_segments.csv"), index=False)
    analytics.customer_segment_summary(segments).to_csv(
        os.path.join(REPORTS_DIR, "customer_segment_summary.csv"), index=False)

    logger.info("Computing inventory turnover and reorder recommendations...")
    analytics.inventory_turnover(transactions, inventory, products).to_csv(
        os.path.join(REPORTS_DIR, "inventory_turnover.csv"), index=False)
    analytics.low_stock_products(inventory, products).to_csv(
        os.path.join(REPORTS_DIR, "low_stock_products.csv"), index=False)
    analytics.reorder_recommendations(inventory, products).to_csv(
        os.path.join(REPORTS_DIR, "reorder_recommendations.csv"), index=False)

    logger.info("KPI calculation complete. Outputs written to %s", REPORTS_DIR)


if __name__ == "__main__":
    main()
