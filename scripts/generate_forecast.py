"""Generate a 3-month sales forecast from historical monthly revenue using a
rolling moving-average model, and export it to CSV (used by Excel/Power BI).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts import analytics
from scripts.config import REPORTS_DIR
from scripts.data_access import load_all_tables
from scripts.logging_setup import get_logger

logger = get_logger(__name__)


def main():
    logger.info("Loading transactions...")
    tables = load_all_tables()
    transactions = tables["sales_transactions"]

    logger.info("Computing monthly revenue history...")
    monthly = analytics.monthly_revenue(transactions)

    logger.info("Generating 3-month moving-average forecast...")
    forecast = analytics.moving_average_forecast(monthly)

    out_path = os.path.join(REPORTS_DIR, "sales_forecast.csv")
    forecast.to_csv(out_path, index=False)

    forecast_only = forecast[forecast["type"] == "forecast"]
    logger.info("Forecast for next %d months:\n%s", len(forecast_only), forecast_only.to_string(index=False))
    logger.info("Forecast written to %s", out_path)


if __name__ == "__main__":
    main()
