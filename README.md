# Retail Sales Analytics Dashboard

A end-to-end BI analytics project for a retail business: synthetic data
generation, a SQL-backed data pipeline, a Flask REST API, an Excel
reporting workbook, and Power BI integration assets, all analyzing sales
performance, customer behavior, and inventory planning.

## Overview

The project simulates a multi-store retailer with 24 months of
transaction history across customers, products, stores and inventory. It
turns that raw data into:

- A cleaned, validated SQLite database
- A REST API (Flask) for sales, customer and inventory KPIs
- A lightweight server-rendered dashboard
- A multi-sheet Excel workbook with charts and formulas
- A set of flat CSV extracts and documentation for building a Power BI report
- A 3-month sales forecast for inventory planning

Everything is reproducible: the same random seed always produces the same
dataset, so KPI numbers, the Excel report and the Power BI extracts stay in
sync.

## Features

- Synthetic but realistic retail dataset (customers, products, stores,
  transactions, inventory) with seasonality and customer purchase behavior
  built in
- Data cleaning, validation and loading pipeline with logging at every step
- Rule-based customer segmentation (RFM-style)
- Moving-average sales forecasting for the next 3 months
- REST API with input validation and structured error responses
- Excel workbook with native formulas and charts, not just static tables
- Power BI data model, DAX measures and dashboard-page guidance
- SQL scripts for schema, sample data, KPI queries and reporting views

## Tech stack

| Layer | Technology |
|---|---|
| Data generation & processing | Python, Pandas, NumPy |
| Database | SQLite (via `sql/create_tables.sql`) |
| Backend API | Flask |
| Reporting | Excel (XlsxWriter) |
| BI / dashboarding | Power BI (data model + DAX, CSV-driven) |

## Folder structure

```
retail-sales-analytics-dashboard/
  backend/                Flask app, templates and static assets
  data/
    raw/                  Freshly generated, unmodified sample data
    processed/            Cleaned CSVs + the SQLite database
    sample/                Reserved for smaller demo/test slices
  scripts/                 Pipeline scripts (generation, cleaning, KPIs, forecast, exports)
  sql/                      Schema, sample inserts, KPI queries, reporting views
  powerbi/                  Power BI guide, data model docs, DAX measures, sample CSVs
  excel/                    Generated Excel workbook
  reports/                  Generated CSV/JSON KPI and forecast outputs
  README.md
  .gitignore
  requirements.txt
```

## Setup instructions

1. **Clone the repository and create a virtual environment:**

   ```bash
   git clone <your-repo-url>
   cd retail-sales-analytics-dashboard
   python -m venv venv
   ```

   Windows:
   ```bash
   venv\Scripts\activate
   ```
   macOS/Linux:
   ```bash
   source venv/bin/activate
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

## How to run the Python scripts

Run them in order from the project root (each step depends on the output
of the previous one):

```bash
python scripts/generate_sample_data.py    # creates data/raw/*.csv
python scripts/clean_transform_data.py    # creates data/processed/*_clean.csv
python scripts/validate_data.py           # validates data/processed/*_clean.csv
python scripts/load_to_database.py        # builds data/processed/retail_sales.db
python scripts/calculate_sales_kpis.py    # writes KPI tables to reports/
python scripts/generate_forecast.py       # writes reports/sales_forecast.csv
python scripts/generate_excel_report.py   # builds excel/retail_sales_report.xlsx
python scripts/export_for_powerbi.py      # writes flat CSVs to powerbi/
```

`validate_data.py` exits with a non-zero status if any check fails, so it
can be used as a pipeline gate (e.g. in CI).

## How to start the Flask backend

```bash
python backend/app.py
```

The API and dashboard are served at `http://127.0.0.1:5000/`. The database
must exist first (run the pipeline scripts above, at least through
`load_to_database.py`); otherwise the API returns a `503` with a message
telling you which scripts to run.

## SQL setup

The schema and reporting views live in `sql/`:

- `create_tables.sql` - table definitions, constraints and indexes for `stores`, `customers`, `products`, `sales_transactions`, `inventory`.
- `insert_sample_data.sql` - a few illustrative rows for manually testing the schema without running the full pipeline.
- `kpi_queries.sql` - standalone KPI queries (monthly revenue, top products, revenue by category/region, purchase frequency, low stock, average order value).
- `reporting_views.sql` - reusable views (`vw_monthly_revenue`, `vw_product_performance`, `vw_customer_summary`, `vw_regional_sales`, `vw_low_stock`) used by the reporting layer.

`load_to_database.py` runs `create_tables.sql` and `reporting_views.sql`
automatically against a fresh SQLite database at
`data/processed/retail_sales.db`. To explore manually:

```bash
sqlite3 data/processed/retail_sales.db
.read sql/kpi_queries.sql
```

## Excel report

`scripts/generate_excel_report.py` produces
`excel/retail_sales_report.xlsx` with six sheets:

| Sheet | Contents |
|---|---|
| Executive Summary | KPI cards, a formula cross-check for average order value, and a monthly revenue trend chart |
| Monthly Revenue | Monthly revenue/transactions/units table with a native `=(this - prior)/prior` growth formula, plus a column chart |
| Product Performance | Top 10 products by revenue with a bar chart, plus revenue by category |
| Customer Segments | Segment summary table with a pie chart of customer count by segment |
| Inventory Forecast | 3-month forecast with a line chart, low-stock products, and reorder recommendations |
| Regional Sales | Revenue by region with a `% of total` formula and a column chart |

## Power BI integration guide

See `powerbi/powerbi-dashboard-guide.md` for the full walkthrough. In short:

1. Import the six CSVs in `powerbi/` (or connect directly to
   `data/processed/retail_sales.db`).
2. Build the star-schema relationships described in `powerbi/data-model.md`.
3. Add the DAX measures from `powerbi/measure-definitions.md`.
4. Build the five suggested pages: **Executive Overview**, **Sales
   Performance**, **Product Analysis**, **Customer Segments**, **Inventory
   Forecast**.

## API endpoint list

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/sales/summary` | Total revenue, transactions, units sold, average order value, latest month growth |
| GET | `/api/sales/revenue-trends` | Monthly revenue, transactions, units sold and growth % |
| GET | `/api/sales/top-products?by=revenue\|units_sold&n=10` | Top N products by revenue or units sold |
| GET | `/api/customers/segments` | Segment summary plus per-customer segment assignment |
| GET | `/api/inventory/forecast` | 3-month sales forecast, low-stock products, reorder recommendations |
| GET | `/api/reports/monthly` | Monthly revenue plus revenue by category and region |
| GET | `/` | Server-rendered dashboard (KPI cards, revenue trend, top products, segments, forecast) |

All endpoints return JSON and respond with `400` for invalid query
parameters, `503` if the database has not been built yet, and `500` with a
generic message for unexpected errors (details are logged server-side, not
leaked to the client).

## KPI definitions

- **Total revenue** - sum of `total_amount` across all transactions.
- **Monthly revenue** - total revenue grouped by calendar month.
- **Revenue growth rate** - percentage change in revenue vs. the prior month.
- **Average order value (AOV)** - total revenue / total transactions.
- **Total transactions** - count of sales transaction rows.
- **Total units sold** - sum of `quantity` across all transactions.
- **Top-selling products** - products ranked by units sold.
- **Top revenue products** - products ranked by revenue.
- **Revenue by category / region** - revenue grouped by product category or store region.
- **Customer purchase frequency** - count of orders per customer.
- **Customer lifetime value (CLV)** - total historical revenue generated by a customer (a simple, transparent definition suited to a reporting context, as opposed to a predictive CLV model).
- **Inventory turnover** - units sold / average stock on hand, per product.
- **Low-stock products** - inventory rows where stock on hand is at or below the reorder level.
- **Reorder recommendations** - for low-stock items, a suggested order quantity that brings stock back up to twice the reorder level.

## Customer segmentation logic

Implemented in `scripts/analytics.py::customer_segments` as a rule-based
(RFM-style) classifier. Each customer is assigned exactly one segment using
the **first matching rule**, evaluated in this order:

1. **New Customer** - signed up within the last 60 days.
2. **High Value** - total spend in the top quartile of all customers AND order count at or above the median.
3. **At Risk** - has purchased before, but nothing in the last 120 days.
4. **Frequent Buyer** - order count in the top quartile.
5. **Discount Shopper** - average discount rate of 15% or higher across their orders.
6. **Low Engagement** - everyone else (low frequency, low spend, no special pattern).

The thresholds (`NEW_CUSTOMER_DAYS`, `AT_RISK_DAYS`,
`DISCOUNT_SHOPPER_THRESHOLD`) are defined in `scripts/config.py` so they can
be tuned without touching the segmentation logic itself.

## Forecasting logic

`scripts/generate_forecast.py` (backed by
`scripts/analytics.py::moving_average_forecast`) implements a **rolling
moving-average forecast**:

1. Start from the actual monthly revenue history.
2. The next month's forecast is the average revenue of the trailing 3 months.
3. That forecast value is appended to the series as if it were an actual,
   so the following month's forecast incorporates it -- this lets the model
   project forward 3 months from a fixed 3-month window.
4. Repeat for a 3-month horizon.

This is intentionally simple and transparent: it has no external
dependencies, is easy to explain to a non-technical stakeholder, and is a
reasonable baseline for short-horizon inventory planning. It will lag
behind sharp trend changes or one-off spikes (e.g. a holiday month) since
it only looks at recent history -- for longer horizons or stronger
seasonality, a model such as Holt-Winters or SARIMA would be a more
appropriate upgrade.

Forecast output is written to `reports/sales_forecast.csv` (actual and
forecast rows distinguished by a `type` column) and is also included in the
Excel workbook's "Inventory Forecast" sheet and the Power BI sample data.

## Screenshots

_Add screenshots of the Flask dashboard, the Excel workbook, and the Power
BI report here once you have them rendered locally._

- `docs/screenshots/dashboard.png`
- `docs/screenshots/excel-executive-summary.png`
- `docs/screenshots/powerbi-overview.png`

## Future improvements

- Replace the moving-average forecast with a seasonality-aware model (e.g. Holt-Winters) once enough multi-year history is available.
- Add authentication and rate limiting to the Flask API before any production use.
- Add automated tests for the analytics functions in `scripts/analytics.py`.
- Support incremental data loads instead of a full rebuild of the database on every run.
- Add a proper data warehouse target (e.g. PostgreSQL) as an alternative to SQLite for larger datasets.
