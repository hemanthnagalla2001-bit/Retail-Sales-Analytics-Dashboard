"""Build the portfolio-ready Excel workbook at excel/retail_sales_report.xlsx.

Sheets: Executive Summary, Monthly Revenue, Product Performance,
Customer Segments, Inventory Forecast, Regional Sales.

Uses XlsxWriter directly (rather than pandas.to_excel) so the workbook can
include native formulas, conditional formatting and charts.
"""
import json
import os
import sys

import pandas as pd
import xlsxwriter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts import analytics
from scripts.config import EXCEL_DIR, REPORTS_DIR
from scripts.data_access import load_all_tables
from scripts.logging_setup import get_logger

logger = get_logger(__name__)

OUTPUT_PATH = os.path.join(EXCEL_DIR, "retail_sales_report.xlsx")


def _formats(workbook: xlsxwriter.Workbook) -> dict:
    return {
        "title": workbook.add_format({"bold": True, "font_size": 16, "font_color": "#1F3864"}),
        "subtitle": workbook.add_format({"italic": True, "font_color": "#666666"}),
        "header": workbook.add_format({
            "bold": True, "bg_color": "#1F3864", "font_color": "white",
            "border": 1, "align": "center", "valign": "vcenter",
        }),
        "kpi_label": workbook.add_format({"bold": True, "font_color": "#1F3864", "font_size": 11}),
        "kpi_value": workbook.add_format({"bold": True, "font_size": 18, "font_color": "#2E7D32"}),
        "currency": workbook.add_format({"num_format": "$#,##0.00", "border": 1}),
        "number": workbook.add_format({"num_format": "#,##0", "border": 1}),
        "percent": workbook.add_format({"num_format": "0.00%", "border": 1}),
        "percent_raw": workbook.add_format({"num_format": "0.00\"%\"", "border": 1}),
        "text": workbook.add_format({"border": 1}),
        "text_center": workbook.add_format({"border": 1, "align": "center"}),
    }


def _write_table(worksheet, df: pd.DataFrame, start_row: int, start_col: int, fmts: dict,
                  currency_cols=(), percent_cols=()):
    for c, col in enumerate(df.columns):
        worksheet.write(start_row, start_col + c, col.replace("_", " ").title(), fmts["header"])

    for r, (_, row) in enumerate(df.iterrows(), start=start_row + 1):
        for c, col in enumerate(df.columns):
            value = row[col]
            cell_fmt = fmts["text"]
            if col in currency_cols:
                cell_fmt = fmts["currency"]
            elif col in percent_cols:
                cell_fmt = fmts["percent_raw"]
            elif isinstance(value, (int,)) or (isinstance(value, float) and float(value).is_integer()
                                                and col not in currency_cols):
                cell_fmt = fmts["number"]
            worksheet.write(start_row + 1 + (r - start_row - 1), start_col + c, value, cell_fmt)

    return start_row + 1 + len(df)


def build_executive_summary(workbook, fmts, summary: dict, monthly: pd.DataFrame):
    ws = workbook.add_worksheet("Executive Summary")
    ws.set_column("A:A", 28)
    ws.set_column("B:F", 18)

    ws.write("A1", "Retail Sales Analytics - Executive Summary", fmts["title"])
    ws.write("A2", "Key performance indicators across the full sales history", fmts["subtitle"])

    kpis = [
        ("Total Revenue", summary["total_revenue"], "$#,##0.00"),
        ("Total Transactions", summary["total_transactions"], "#,##0"),
        ("Total Units Sold", summary["total_units_sold"], "#,##0"),
        ("Average Order Value", summary["average_order_value"], "$#,##0.00"),
        ("Latest Month Revenue Growth", summary["latest_month_revenue_growth_pct"], "0.00\"%\""),
    ]
    row = 4
    for label, value, num_format in kpis:
        ws.write(row, 0, label, fmts["kpi_label"])
        value_format = workbook.add_format({"bold": True, "font_size": 16, "font_color": "#2E7D32",
                                              "num_format": num_format})
        ws.write(row, 1, value, value_format)
        row += 1

    # Formula-driven cross-check: AOV recomputed from totals already on this sheet.
    ws.write(row + 1, 0, "Average Order Value (formula check)", fmts["kpi_label"])
    ws.write_formula(row + 1, 1, "=B5/B6", workbook.add_format({"num_format": "$#,##0.00", "border": 1}))

    chart_row = 4
    table_start = row + 4
    ws.write(table_start, 0, "Monthly Revenue Trend", fmts["kpi_label"])
    last_row = _write_table(ws, monthly[["month", "revenue"]], table_start + 1, 0, fmts,
                             currency_cols=("revenue",))

    chart = workbook.add_chart({"type": "line"})
    chart.add_series({
        "name": "Revenue",
        "categories": ["Executive Summary", table_start + 2, 0, last_row, 0],
        "values": ["Executive Summary", table_start + 2, 1, last_row, 1],
        "line": {"color": "#2E7D32", "width": 2.5},
    })
    chart.set_title({"name": "Monthly Revenue Trend"})
    chart.set_size({"width": 560, "height": 320})
    ws.insert_chart(chart_row, 3, chart)


def build_monthly_revenue(workbook, fmts, monthly: pd.DataFrame):
    ws = workbook.add_worksheet("Monthly Revenue")
    ws.set_column("A:E", 16)
    ws.write("A1", "Monthly Revenue", fmts["title"])

    start_row = 3
    cols = ["month", "revenue", "transactions", "units_sold"]
    table = monthly[cols]
    last_row = _write_table(ws, table, start_row, 0, fmts, currency_cols=("revenue",))

    # Native formula for month-over-month growth, instead of a precomputed value.
    ws.write(start_row, 4, "Revenue Growth %", fmts["header"])
    for r in range(start_row + 1, last_row + 1):
        if r == start_row + 1:
            ws.write(r, 4, 0, fmts["percent"])
        else:
            ws.write_formula(r, 4, f"=(B{r+1}-B{r})/B{r}", fmts["percent"])

    chart = workbook.add_chart({"type": "column"})
    chart.add_series({
        "name": "Revenue",
        "categories": ["Monthly Revenue", start_row + 1, 0, last_row, 0],
        "values": ["Monthly Revenue", start_row + 1, 1, last_row, 1],
        "fill": {"color": "#1F3864"},
    })
    chart.set_title({"name": "Monthly Revenue"})
    chart.set_size({"width": 700, "height": 350})
    ws.insert_chart(start_row, 6, chart)


def build_product_performance(workbook, fmts, top_products: pd.DataFrame, by_category: pd.DataFrame):
    ws = workbook.add_worksheet("Product Performance")
    ws.set_column("A:F", 22)
    ws.write("A1", "Product Performance", fmts["title"])

    ws.write("A3", "Top 10 Products by Revenue", fmts["kpi_label"])
    last_row = _write_table(ws, top_products, 4, 0, fmts, currency_cols=("revenue",))

    chart = workbook.add_chart({"type": "bar"})
    chart.add_series({
        "name": "Revenue",
        "categories": ["Product Performance", 5, 1, last_row, 1],
        "values": ["Product Performance", 5, 4, last_row, 4],
        "fill": {"color": "#2E7D32"},
    })
    chart.set_title({"name": "Top Products by Revenue"})
    chart.set_size({"width": 600, "height": 320})
    ws.insert_chart(4, 7, chart)

    cat_start = last_row + 3
    ws.write(cat_start, 0, "Revenue by Category", fmts["kpi_label"])
    _write_table(ws, by_category, cat_start + 1, 0, fmts, currency_cols=("revenue",))


def build_customer_segments(workbook, fmts, segment_summary: pd.DataFrame):
    ws = workbook.add_worksheet("Customer Segments")
    ws.set_column("A:D", 22)
    ws.write("A1", "Customer Segments", fmts["title"])

    last_row = _write_table(ws, segment_summary, 3, 0, fmts, currency_cols=("total_spent",))

    chart = workbook.add_chart({"type": "pie"})
    chart.add_series({
        "name": "Customers by Segment",
        "categories": ["Customer Segments", 4, 0, last_row, 0],
        "values": ["Customer Segments", 4, 1, last_row, 1],
    })
    chart.set_title({"name": "Customer Count by Segment"})
    chart.set_size({"width": 520, "height": 320})
    ws.insert_chart(3, 5, chart)


def build_inventory_forecast(workbook, fmts, forecast: pd.DataFrame, low_stock: pd.DataFrame,
                              reorder: pd.DataFrame):
    ws = workbook.add_worksheet("Inventory Forecast")
    ws.set_column("A:H", 20)
    ws.write("A1", "Sales Forecast & Inventory Planning", fmts["title"])

    ws.write("A3", "3-Month Sales Forecast (moving average)", fmts["kpi_label"])
    last_row = _write_table(ws, forecast, 4, 0, fmts, currency_cols=("revenue",))

    chart = workbook.add_chart({"type": "line"})
    chart.add_series({
        "name": "Revenue (actual + forecast)",
        "categories": ["Inventory Forecast", 5, 0, last_row, 0],
        "values": ["Inventory Forecast", 5, 1, last_row, 1],
        "line": {"color": "#C00000", "width": 2.5},
    })
    chart.set_title({"name": "Sales Forecast"})
    chart.set_size({"width": 620, "height": 320})
    ws.insert_chart(3, 4, chart)

    stock_start = last_row + 3
    ws.write(stock_start, 0, "Low Stock Products", fmts["kpi_label"])
    cols = ["product_id", "product_name", "store_id", "stock_on_hand", "reorder_level", "units_below_reorder"]
    next_row = _write_table(ws, low_stock[cols].head(20), stock_start + 1, 0, fmts)

    reorder_start = next_row + 3
    ws.write(reorder_start, 0, "Reorder Recommendations", fmts["kpi_label"])
    _write_table(ws, reorder.head(20), reorder_start + 1, 0, fmts)


def build_regional_sales(workbook, fmts, by_region: pd.DataFrame):
    ws = workbook.add_worksheet("Regional Sales")
    ws.set_column("A:D", 20)
    ws.write("A1", "Regional Sales", fmts["title"])

    last_row = _write_table(ws, by_region, 3, 0, fmts, currency_cols=("revenue",))

    ws.write(3, 4, "% of Total Revenue", fmts["header"])
    total_cell_row = last_row + 2
    ws.write_formula(total_cell_row, 1, f"=SUM(B5:B{last_row+1})",
                      workbook.add_format({"num_format": "$#,##0.00", "bold": True}))
    ws.write(total_cell_row, 0, "Grand Total", workbook.add_format({"bold": True}))
    for r in range(4, last_row + 1):
        ws.write_formula(r, 4, f"=B{r+1}/$B${total_cell_row+1}", fmts["percent"])

    chart = workbook.add_chart({"type": "column"})
    chart.add_series({
        "name": "Revenue",
        "categories": ["Regional Sales", 4, 0, last_row, 0],
        "values": ["Regional Sales", 4, 1, last_row, 1],
        "fill": {"color": "#1F3864"},
    })
    chart.set_title({"name": "Revenue by Region"})
    chart.set_size({"width": 600, "height": 320})
    ws.insert_chart(3, 6, chart)


def main():
    logger.info("Loading tables and computing report inputs...")
    tables = load_all_tables()
    transactions = tables["sales_transactions"]
    products = tables["products"]
    customers = tables["customers"]
    stores = tables["stores"]
    inventory = tables["inventory"]

    summary = analytics.sales_summary(transactions)
    monthly = analytics.monthly_revenue(transactions)
    top_rev_products = analytics.top_products(transactions, products, n=10, by="revenue")
    by_category = analytics.revenue_by_category(transactions, products)
    by_region = analytics.revenue_by_region(transactions, stores)
    segments = analytics.customer_segments(transactions, customers)
    segment_summary = analytics.customer_segment_summary(segments)
    forecast = analytics.moving_average_forecast(monthly)
    low_stock = analytics.low_stock_products(inventory, products)
    reorder = analytics.reorder_recommendations(inventory, products)

    logger.info("Writing workbook to %s", OUTPUT_PATH)
    workbook = xlsxwriter.Workbook(OUTPUT_PATH)
    fmts = _formats(workbook)

    build_executive_summary(workbook, fmts, summary, monthly)
    build_monthly_revenue(workbook, fmts, monthly)
    build_product_performance(workbook, fmts, top_rev_products, by_category)
    build_customer_segments(workbook, fmts, segment_summary)
    build_inventory_forecast(workbook, fmts, forecast, low_stock, reorder)
    build_regional_sales(workbook, fmts, by_region)

    workbook.close()
    logger.info("Excel report generated successfully.")


if __name__ == "__main__":
    main()
