"""Flask application exposing the retail sales analytics REST API and a
small server-rendered dashboard.

Run with:
    python backend/app.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, render_template, request

from backend.db import DatabaseNotReadyError, get_tables
from scripts import analytics
from scripts.logging_setup import get_logger

logger = get_logger(__name__)

ALLOWED_TOP_PRODUCTS_BY = {"revenue", "units_sold"}


def create_app() -> Flask:
    app = Flask(__name__)

    @app.errorhandler(DatabaseNotReadyError)
    def handle_db_not_ready(error):
        return jsonify({"error": str(error)}), 503

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, DatabaseNotReadyError):
            raise error
        logger.exception("Unhandled error while processing request")
        return jsonify({"error": "Internal server error"}), 500

    @app.route("/api/sales/summary")
    def sales_summary():
        tables = get_tables()
        return jsonify(analytics.sales_summary(tables["sales_transactions"]))

    @app.route("/api/sales/revenue-trends")
    def revenue_trends():
        tables = get_tables()
        monthly = analytics.monthly_revenue(tables["sales_transactions"])
        return jsonify(monthly.to_dict(orient="records"))

    @app.route("/api/sales/top-products")
    def top_products():
        by = request.args.get("by", "revenue")
        if by not in ALLOWED_TOP_PRODUCTS_BY:
            return jsonify({"error": f"'by' must be one of {sorted(ALLOWED_TOP_PRODUCTS_BY)}"}), 400

        try:
            n = int(request.args.get("n", 10))
        except ValueError:
            return jsonify({"error": "'n' must be an integer"}), 400
        if n <= 0 or n > 100:
            return jsonify({"error": "'n' must be between 1 and 100"}), 400

        tables = get_tables()
        result = analytics.top_products(tables["sales_transactions"], tables["products"], n=n, by=by)
        return jsonify(result.to_dict(orient="records"))

    @app.route("/api/customers/segments")
    def customer_segments():
        tables = get_tables()
        segments = analytics.customer_segments(tables["sales_transactions"], tables["customers"])
        summary = analytics.customer_segment_summary(segments)
        return jsonify({
            "summary": summary.to_dict(orient="records"),
            "customers": segments.drop(columns=["signup_date", "last_purchase_date"], errors="ignore")
            .to_dict(orient="records"),
        })

    @app.route("/api/inventory/forecast")
    def inventory_forecast():
        tables = get_tables()
        monthly = analytics.monthly_revenue(tables["sales_transactions"])
        forecast = analytics.moving_average_forecast(monthly)
        low_stock = analytics.low_stock_products(tables["inventory"], tables["products"])
        reorder = analytics.reorder_recommendations(tables["inventory"], tables["products"])
        return jsonify({
            "sales_forecast": forecast.to_dict(orient="records"),
            "low_stock_products": low_stock.to_dict(orient="records"),
            "reorder_recommendations": reorder.to_dict(orient="records"),
        })

    @app.route("/api/reports/monthly")
    def monthly_report():
        tables = get_tables()
        transactions = tables["sales_transactions"]
        monthly = analytics.monthly_revenue(transactions)
        by_category = analytics.revenue_by_category(transactions, tables["products"])
        by_region = analytics.revenue_by_region(transactions, tables["stores"])
        return jsonify({
            "monthly_revenue": monthly.to_dict(orient="records"),
            "revenue_by_category": by_category.to_dict(orient="records"),
            "revenue_by_region": by_region.to_dict(orient="records"),
        })

    @app.route("/")
    def dashboard():
        try:
            tables = get_tables()
        except DatabaseNotReadyError as exc:
            return render_template("dashboard.html", ready=False, message=str(exc))

        transactions = tables["sales_transactions"]
        summary = analytics.sales_summary(transactions)
        monthly_full = analytics.monthly_revenue(transactions)
        top_rev_products = analytics.top_products(transactions, tables["products"], n=5, by="revenue")
        segments = analytics.customer_segments(transactions, tables["customers"])
        segment_summary = analytics.customer_segment_summary(segments)
        forecast = analytics.moving_average_forecast(monthly_full)
        forecast_only = forecast[forecast["type"] == "forecast"]

        return render_template(
            "dashboard.html",
            ready=True,
            summary=summary,
            monthly=monthly_full.tail(12).to_dict(orient="records"),
            top_products=top_rev_products.to_dict(orient="records"),
            segments=segment_summary.to_dict(orient="records"),
            forecast=forecast_only.to_dict(orient="records"),
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
