# Power BI Dashboard Guide

This guide describes how to build a Power BI report on top of the data
exported to this folder. See `data-model.md` for the table relationships
and `measure-definitions.md` for the DAX measures referenced below.

## Getting started

1. Open Power BI Desktop and choose **Get Data > Text/CSV**.
2. Import all six files in this folder (`sample-customers.csv`,
   `sample-products.csv`, `sample-sales-transactions.csv`,
   `sample-inventory.csv`, `sample-stores.csv`, `sample-sales-summary.csv`).
3. In Power Query, rename the tables to `Customers`, `Products`, `Stores`,
   `SalesTransactions`, `Inventory` and `SalesSummary` respectively, and set
   column types as described in `data-model.md`.
4. Build the relationships and Date table described in `data-model.md`.
5. Add the DAX measures from `measure-definitions.md`.
6. Build the five report pages below.

For a live connection instead of static CSVs, point Power BI's SQLite
connector (via an ODBC driver) at `data/processed/retail_sales.db` and use
the views in `sql/reporting_views.sql` as your source queries.

## Suggested dashboard pages

### 1. Executive Overview
- KPI cards: Total Revenue, Total Transactions, Average Order Value, Units Sold, Revenue Growth %.
- Line chart: revenue trend by month (`Date[Date]` on axis, `[Total Revenue]` on values).
- Donut chart: revenue by category.
- Map or bar chart: revenue by region.

### 2. Sales Performance
- Line/area chart: monthly revenue vs. prior year (using `Revenue Previous Month` style measures).
- Matrix: month x region revenue.
- Bar chart: revenue by payment method.
- Table: revenue by store with Average Order Value.

### 3. Product Analysis
- Bar chart: top 10 products by revenue (`[Top Product Revenue]` or `[Total Revenue]` with Products on axis).
- Treemap: revenue by category / sub-category.
- Scatter chart: units sold vs. revenue per product, sized by order count.
- Table: product-level detail with category, supplier, revenue, units sold.

### 4. Customer Segments
- Donut/bar chart: customer count by segment (compute segment in Power Query
  using the same rules as `scripts/analytics.py::customer_segments`, or
  import the `customer_segments.csv` report output directly).
- KPI cards: Customer Count, Repeat Customer Rate.
- Table: customers with total spent, order count, segment, loyalty tier.
- Bar chart: average order value by loyalty tier.

### 5. Inventory Forecast
- Line chart: actual + forecast revenue (import `reports/sales_forecast.csv`
  for the forecast series, distinguished from actuals by the `type` column).
- KPI card: Low Stock Count.
- Table: low-stock products with stock on hand, reorder level, recommended order quantity.
- Bar chart: inventory turnover by category.

## Slicers and filters

Add a slicer panel (synced across pages via **View > Sync Slicers**) with:
- Date range (`Date[Date]`)
- Region (`Stores[region]`)
- Category (`Products[category]`)
- Customer segment
- Loyalty tier

## Recommended visuals checklist

- KPI cards for headline numbers (always visible at the top of each page).
- Line/area charts for anything over time (revenue, forecast).
- Bar/column charts for category, region and product comparisons.
- Donut/pie charts sparingly, only for segment/category share-of-total.
- Tables/matrices for drill-down detail (top products, low-stock list, customer list).
- Conditional formatting (data bars or color scales) on the low-stock and
  reorder-recommendation tables to flag urgency.
