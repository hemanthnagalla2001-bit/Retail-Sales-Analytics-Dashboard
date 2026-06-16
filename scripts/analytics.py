"""Core analytics functions shared by the offline reporting scripts and the
Flask API layer, so the business logic is defined exactly once.

All functions are pure: they take pandas DataFrames in and return DataFrames
or plain dicts out, with no file or database I/O. Callers are responsible for
loading inputs and persisting outputs.
"""
import numpy as np
import pandas as pd

from scripts.config import (
    NEW_CUSTOMER_DAYS,
    AT_RISK_DAYS,
    DISCOUNT_SHOPPER_THRESHOLD,
    FORECAST_WINDOW,
    FORECAST_HORIZON,
)


def sales_summary(transactions: pd.DataFrame) -> dict:
    total_revenue = float(transactions["total_amount"].sum())
    total_transactions = int(len(transactions))
    total_units_sold = int(transactions["quantity"].sum())
    average_order_value = float(transactions["total_amount"].mean()) if total_transactions else 0.0

    monthly = monthly_revenue(transactions)
    growth_rate = float(monthly["revenue_growth_pct"].iloc[-1]) if len(monthly) > 1 else 0.0

    return {
        "total_revenue": round(total_revenue, 2),
        "total_transactions": total_transactions,
        "total_units_sold": total_units_sold,
        "average_order_value": round(average_order_value, 2),
        "latest_month_revenue_growth_pct": round(growth_rate, 2),
    }


def monthly_revenue(transactions: pd.DataFrame) -> pd.DataFrame:
    df = transactions.copy()
    df["month"] = pd.to_datetime(df["transaction_date"]).dt.strftime("%Y-%m")
    monthly = (
        df.groupby("month")
        .agg(revenue=("total_amount", "sum"), transactions=("transaction_id", "count"),
             units_sold=("quantity", "sum"))
        .reset_index()
        .sort_values("month")
    )
    monthly["revenue"] = monthly["revenue"].round(2)
    monthly["revenue_growth_pct"] = (monthly["revenue"].pct_change() * 100).round(2).fillna(0.0)
    return monthly.reset_index(drop=True)


def top_products(transactions: pd.DataFrame, products: pd.DataFrame, n: int = 10,
                  by: str = "revenue") -> pd.DataFrame:
    merged = transactions.merge(products, on="product_id", how="left")
    grouped = (
        merged.groupby(["product_id", "product_name", "category"])
        .agg(units_sold=("quantity", "sum"), revenue=("total_amount", "sum"),
             order_count=("transaction_id", "count"))
        .reset_index()
    )
    grouped["revenue"] = grouped["revenue"].round(2)
    sort_col = "revenue" if by == "revenue" else "units_sold"
    return grouped.sort_values(sort_col, ascending=False).head(n).reset_index(drop=True)


def revenue_by_category(transactions: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    merged = transactions.merge(products, on="product_id", how="left")
    grouped = (
        merged.groupby("category")
        .agg(revenue=("total_amount", "sum"), units_sold=("quantity", "sum"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    grouped["revenue"] = grouped["revenue"].round(2)
    return grouped.reset_index(drop=True)


def revenue_by_region(transactions: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    merged = transactions.merge(stores, on="store_id", how="left")
    grouped = (
        merged.groupby("region")
        .agg(revenue=("total_amount", "sum"), transactions=("transaction_id", "count"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    grouped["revenue"] = grouped["revenue"].round(2)
    return grouped.reset_index(drop=True)


def customer_purchase_frequency(transactions: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        transactions.groupby("customer_id")
        .agg(order_count=("transaction_id", "count"), total_spent=("total_amount", "sum"))
        .reset_index()
    )
    grouped["total_spent"] = grouped["total_spent"].round(2)
    merged = customers[["customer_id", "customer_name"]].merge(grouped, on="customer_id", how="left")
    merged["order_count"] = merged["order_count"].fillna(0).astype(int)
    merged["total_spent"] = merged["total_spent"].fillna(0.0)
    return merged.sort_values("order_count", ascending=False).reset_index(drop=True)


def customer_lifetime_value(transactions: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    """Historical customer lifetime value: total revenue generated to date.

    A simple, transparent CLV definition appropriate for a reporting context
    (as opposed to a predictive CLV model). See README for the full rationale.
    """
    grouped = (
        transactions.groupby("customer_id")
        .agg(lifetime_value=("total_amount", "sum"), order_count=("transaction_id", "count"))
        .reset_index()
    )
    grouped["lifetime_value"] = grouped["lifetime_value"].round(2)
    merged = customers[["customer_id", "customer_name", "loyalty_tier"]].merge(
        grouped, on="customer_id", how="left")
    merged["lifetime_value"] = merged["lifetime_value"].fillna(0.0)
    merged["order_count"] = merged["order_count"].fillna(0).astype(int)
    return merged.sort_values("lifetime_value", ascending=False).reset_index(drop=True)


def customer_segments(transactions: pd.DataFrame, customers: pd.DataFrame,
                       reference_date: pd.Timestamp = None) -> pd.DataFrame:
    """Rule-based RFM-style segmentation.

    Each customer is assigned exactly one segment using the first matching
    rule, evaluated in this priority order:

      1. New Customer    - signed up within the last NEW_CUSTOMER_DAYS days
      2. High Value      - total spend in the top quartile AND order count
                            at/above the median
      3. At Risk         - has purchased before but nothing in the last
                            AT_RISK_DAYS days
      4. Frequent Buyer   - order count in the top quartile
      5. Discount Shopper - average discount rate above DISCOUNT_SHOPPER_THRESHOLD
      6. Low Engagement   - everyone else (low frequency / low spend)
    """
    txn = transactions.copy()
    txn["transaction_date"] = pd.to_datetime(txn["transaction_date"])
    if reference_date is None:
        reference_date = txn["transaction_date"].max()

    agg = (
        txn.groupby("customer_id")
        .agg(order_count=("transaction_id", "count"),
             total_spent=("total_amount", "sum"),
             avg_discount=("discount", "mean"),
             last_purchase_date=("transaction_date", "max"))
        .reset_index()
    )

    customers_local = customers.copy()
    customers_local["signup_date"] = pd.to_datetime(customers_local["signup_date"])

    merged = customers_local[["customer_id", "customer_name", "signup_date"]].merge(
        agg, on="customer_id", how="left")
    merged["order_count"] = merged["order_count"].fillna(0).astype(int)
    merged["total_spent"] = merged["total_spent"].fillna(0.0)
    merged["avg_discount"] = merged["avg_discount"].fillna(0.0)

    merged["days_since_signup"] = (reference_date - merged["signup_date"]).dt.days
    merged["days_since_last_purchase"] = (reference_date - merged["last_purchase_date"]).dt.days

    spend_q3 = merged.loc[merged["total_spent"] > 0, "total_spent"].quantile(0.75)
    freq_q3 = merged.loc[merged["order_count"] > 0, "order_count"].quantile(0.75)
    freq_median = merged.loc[merged["order_count"] > 0, "order_count"].median()

    def classify(row):
        if row["days_since_signup"] <= NEW_CUSTOMER_DAYS:
            return "New Customer"
        if row["order_count"] == 0:
            return "Low Engagement"
        if row["total_spent"] >= spend_q3 and row["order_count"] >= freq_median:
            return "High Value"
        if pd.isna(row["days_since_last_purchase"]) or row["days_since_last_purchase"] > AT_RISK_DAYS:
            return "At Risk"
        if row["order_count"] >= freq_q3:
            return "Frequent Buyer"
        if row["avg_discount"] >= DISCOUNT_SHOPPER_THRESHOLD:
            return "Discount Shopper"
        return "Low Engagement"

    merged["segment"] = merged.apply(classify, axis=1)
    return merged


def customer_segment_summary(segments: pd.DataFrame) -> pd.DataFrame:
    summary = (
        segments.groupby("segment")
        .agg(customer_count=("customer_id", "count"),
             total_spent=("total_spent", "sum"),
             avg_order_count=("order_count", "mean"))
        .reset_index()
    )
    summary["total_spent"] = summary["total_spent"].round(2)
    summary["avg_order_count"] = summary["avg_order_count"].round(2)
    return summary.sort_values("total_spent", ascending=False).reset_index(drop=True)


def inventory_turnover(transactions: pd.DataFrame, inventory: pd.DataFrame,
                        products: pd.DataFrame) -> pd.DataFrame:
    """Approximate turnover = units sold / average stock on hand, per product."""
    units_sold = transactions.groupby("product_id")["quantity"].sum().rename("units_sold")
    avg_stock = inventory.groupby("product_id")["stock_on_hand"].mean().rename("avg_stock_on_hand")

    merged = pd.concat([units_sold, avg_stock], axis=1).reset_index().fillna(0)
    merged = merged.merge(products[["product_id", "product_name", "category"]], on="product_id", how="left")
    merged["turnover_ratio"] = merged.apply(
        lambda r: round(r["units_sold"] / r["avg_stock_on_hand"], 2) if r["avg_stock_on_hand"] > 0 else 0.0,
        axis=1,
    )
    return merged.sort_values("turnover_ratio", ascending=False).reset_index(drop=True)


def low_stock_products(inventory: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    merged = inventory.merge(products[["product_id", "product_name", "category"]], on="product_id", how="left")
    low_stock = merged[merged["stock_on_hand"] <= merged["reorder_level"]].copy()
    low_stock["units_below_reorder"] = low_stock["reorder_level"] - low_stock["stock_on_hand"]
    return low_stock.sort_values("units_below_reorder", ascending=False).reset_index(drop=True)


def reorder_recommendations(inventory: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """Recommend restocking to twice the reorder level for items at/below threshold."""
    low_stock = low_stock_products(inventory, products)
    low_stock["recommended_order_qty"] = (low_stock["reorder_level"] * 2 - low_stock["stock_on_hand"]).clip(lower=0)
    cols = ["inventory_id", "product_id", "product_name", "category", "store_id",
            "stock_on_hand", "reorder_level", "recommended_order_qty"]
    return low_stock[cols].reset_index(drop=True)


def moving_average_forecast(monthly: pd.DataFrame, window: int = FORECAST_WINDOW,
                             horizon: int = FORECAST_HORIZON) -> pd.DataFrame:
    """Rolling moving-average forecast.

    Each forecast period's value is the average of the trailing `window`
    months, where months already forecast feed back in as if they were
    actuals. This is intentionally simple and explainable for a planning
    aid, see README for the full rationale.
    """
    history = monthly[["month", "revenue"]].copy()
    revenue_values = history["revenue"].tolist()

    last_month = pd.Period(history["month"].iloc[-1], freq="M")
    forecast_rows = []
    for _ in range(horizon):
        next_month = last_month + 1
        forecast_value = round(float(np.mean(revenue_values[-window:])), 2)
        forecast_rows.append({"month": str(next_month), "revenue": forecast_value, "type": "forecast"})
        revenue_values.append(forecast_value)
        last_month = next_month

    history["type"] = "actual"
    forecast_df = pd.DataFrame(forecast_rows)
    return pd.concat([history, forecast_df], ignore_index=True)
