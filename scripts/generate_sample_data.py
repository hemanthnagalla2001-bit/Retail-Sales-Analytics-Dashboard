"""Generate realistic synthetic retail datasets used throughout the project.

Produces five CSV files in data/raw/:
    customers.csv, products.csv, sales_transactions.csv,
    inventory.csv, stores.csv

The generation is fully reproducible (fixed random seed) so the rest of the
pipeline always sees the same numbers on a fresh run.
"""
import os
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.config import RAW_FILES, RANDOM_SEED, DATA_SAMPLE_DIR
from scripts.logging_setup import get_logger

logger = get_logger(__name__)

N_CUSTOMERS = 800
N_PRODUCTS = 90
N_TRANSACTIONS = 22000
HISTORY_MONTHS = 24

STORES = [
    ("ST001", "Downtown Flagship", "New York", "New York", "Northeast"),
    ("ST002", "Riverside Mall", "Chicago", "Illinois", "Midwest"),
    ("ST003", "Sunset Plaza", "Los Angeles", "California", "West"),
    ("ST004", "Harbor View", "Houston", "Texas", "South"),
    ("ST005", "Lakeside Center", "Seattle", "Washington", "West"),
    ("ST006", "Midtown Square", "Atlanta", "Georgia", "South"),
    ("ST007", "Uptown Commons", "Boston", "Massachusetts", "Northeast"),
    ("ST008", "Capitol District", "Denver", "Colorado", "Midwest"),
]

CITIES = [s[2] for s in STORES] + ["Miami", "Phoenix", "Dallas", "Portland", "Austin"]

CATEGORY_TREE = {
    "Electronics": ["Smartphones", "Laptops", "Audio", "Accessories"],
    "Apparel": ["Men", "Women", "Kids", "Footwear"],
    "Home & Kitchen": ["Cookware", "Furniture", "Decor", "Appliances"],
    "Beauty": ["Skincare", "Haircare", "Makeup", "Fragrance"],
    "Sports": ["Fitness", "Outdoor", "Team Sports", "Cycling"],
    "Grocery": ["Beverages", "Snacks", "Staples", "Organic"],
    "Toys": ["Educational", "Action Figures", "Board Games", "Outdoor Play"],
}

SUPPLIERS = [
    "NorthStar Distribution", "Pacific Trade Co", "BlueOak Wholesale",
    "Summit Goods Ltd", "Evergreen Supply", "Meridian Imports",
    "Coastal Sourcing Inc", "Anchor Point Trading",
]

PAYMENT_METHODS = ["Credit Card", "Debit Card", "Cash", "Mobile Wallet", "Net Banking"]
GENDERS = ["Male", "Female"]
AGE_GROUPS = ["18-25", "26-35", "36-45", "46-55", "56-65", "66+"]
LOYALTY_TIERS = ["Bronze", "Silver", "Gold", "Platinum"]

# Relative monthly seasonality multiplier (index 0 = January).
SEASONALITY = [0.85, 0.82, 0.92, 0.95, 1.0, 1.02, 0.98, 0.95, 1.0, 1.08, 1.25, 1.45]


def _today():
    return date.today()


def generate_stores() -> pd.DataFrame:
    df = pd.DataFrame(STORES, columns=["store_id", "store_name", "city", "province", "region"])
    return df


def generate_products(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    pid = 1
    categories = list(CATEGORY_TREE.keys())
    for _ in range(N_PRODUCTS):
        category = categories[pid % len(categories)] if pid <= len(categories) else rng.choice(categories)
        sub_category = rng.choice(CATEGORY_TREE[category])
        price_ranges = {
            "Electronics": (40, 1500),
            "Apparel": (10, 180),
            "Home & Kitchen": (15, 600),
            "Beauty": (5, 120),
            "Sports": (10, 400),
            "Grocery": (2, 60),
            "Toys": (5, 150),
        }
        low, high = price_ranges[category]
        unit_price = round(float(rng.uniform(low, high)), 2)
        supplier = rng.choice(SUPPLIERS)
        rows.append({
            "product_id": f"P{pid:04d}",
            "product_name": f"{sub_category} {category.split()[0]} Item {pid}",
            "category": category,
            "sub_category": sub_category,
            "unit_price": unit_price,
            "supplier": supplier,
        })
        pid += 1
    return pd.DataFrame(rows)


def generate_customers(rng: np.random.Generator) -> pd.DataFrame:
    first_names = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
                   "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
                   "Thomas", "Sarah", "Charles", "Karen", "Daniel", "Nancy", "Matthew", "Lisa",
                   "Anthony", "Betty", "Mark", "Margaret", "Donald", "Sandra"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
                  "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
                  "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White"]

    start = _today() - timedelta(days=3 * 365)
    end = _today() - timedelta(days=1)
    span_days = (end - start).days

    rows = []
    for i in range(1, N_CUSTOMERS + 1):
        signup_offset = int(rng.triangular(0, span_days * 0.6, span_days))
        signup_date = start + timedelta(days=signup_offset)
        rows.append({
            "customer_id": f"C{i:05d}",
            "customer_name": f"{rng.choice(first_names)} {rng.choice(last_names)}",
            "gender": rng.choice(GENDERS),
            "age_group": rng.choice(AGE_GROUPS, p=[0.18, 0.27, 0.22, 0.16, 0.11, 0.06]),
            "city": rng.choice(CITIES),
            "loyalty_tier": rng.choice(LOYALTY_TIERS, p=[0.40, 0.32, 0.20, 0.08]),
            "signup_date": signup_date.isoformat(),
        })
    df = pd.DataFrame(rows)
    # Behaviour weights drive purchase frequency/discount affinity downstream;
    # not exported, only used in-memory while generating transactions.
    df.attrs["purchase_weight"] = rng.lognormal(mean=0.0, sigma=0.9, size=len(df))
    df.attrs["discount_affinity"] = rng.beta(2, 6, size=len(df))
    return df


def _month_transaction_counts(total: int) -> list:
    """Distribute total transaction count across HISTORY_MONTHS with trend + seasonality."""
    weights = []
    for m in range(HISTORY_MONTHS):
        month_index = (_today().month - 1 - (HISTORY_MONTHS - 1 - m)) % 12
        trend = 1.0 + (m / HISTORY_MONTHS) * 0.35  # gradual growth over time
        weights.append(SEASONALITY[month_index] * trend)
    weights = np.array(weights)
    weights = weights / weights.sum()
    counts = (weights * total).round().astype(int)
    diff = total - counts.sum()
    counts[-1] += diff
    return counts.tolist()


def generate_sales_transactions(rng: np.random.Generator, customers: pd.DataFrame,
                                 products: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    purchase_weight = customers.attrs["purchase_weight"]
    discount_affinity = customers.attrs["discount_affinity"]
    customer_probs = purchase_weight / purchase_weight.sum()

    product_ids = products["product_id"].to_numpy()
    product_prices = dict(zip(products["product_id"], products["unit_price"]))
    store_ids = stores["store_id"].to_numpy()

    monthly_counts = _month_transaction_counts(N_TRANSACTIONS)
    rows = []
    txn_no = 1

    last_month_start = date(_today().year, _today().month, 1)
    for m, count in enumerate(monthly_counts):
        months_back = HISTORY_MONTHS - 1 - m
        year = last_month_start.year
        month = last_month_start.month - months_back
        while month <= 0:
            month += 12
            year -= 1
        month_start = date(year, month, 1)
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        days_in_month = (next_month - month_start).days

        for _ in range(count):
            cust_idx = rng.choice(len(customers), p=customer_probs)
            customer_row = customers.iloc[cust_idx]
            product_id = rng.choice(product_ids)
            store_id = rng.choice(store_ids)
            quantity = int(rng.integers(1, 6))
            unit_price = float(product_prices[product_id])

            affinity = discount_affinity[cust_idx]
            discount = float(np.clip(rng.normal(loc=affinity * 0.3, scale=0.05), 0, 0.45))
            discount = round(discount, 2)

            total_amount = round(quantity * unit_price * (1 - discount), 2)
            txn_day = month_start + timedelta(days=int(rng.integers(0, days_in_month)))

            rows.append({
                "transaction_id": f"T{txn_no:07d}",
                "transaction_date": txn_day.isoformat(),
                "customer_id": customer_row["customer_id"],
                "product_id": product_id,
                "store_id": store_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount": discount,
                "total_amount": total_amount,
                "payment_method": rng.choice(PAYMENT_METHODS, p=[0.34, 0.28, 0.14, 0.16, 0.08]),
            })
            txn_no += 1

    df = pd.DataFrame(rows)
    df = df.sort_values("transaction_date").reset_index(drop=True)
    return df


def generate_inventory(rng: np.random.Generator, products: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    rows = []
    inv_id = 1
    for _, product in products.iterrows():
        for _, store in stores.iterrows():
            reorder_level = int(rng.integers(15, 50))
            stock_on_hand = int(rng.integers(0, 200))
            restock_offset = int(rng.integers(1, 45))
            last_restock_date = _today() - timedelta(days=restock_offset)
            rows.append({
                "inventory_id": f"INV{inv_id:05d}",
                "product_id": product["product_id"],
                "store_id": store["store_id"],
                "stock_on_hand": stock_on_hand,
                "reorder_level": reorder_level,
                "last_restock_date": last_restock_date.isoformat(),
            })
            inv_id += 1
    return pd.DataFrame(rows)


def main():
    rng = np.random.default_rng(RANDOM_SEED)

    logger.info("Generating stores...")
    stores = generate_stores()

    logger.info("Generating products...")
    products = generate_products(rng)

    logger.info("Generating customers...")
    customers = generate_customers(rng)

    logger.info("Generating sales transactions (this may take a few seconds)...")
    transactions = generate_sales_transactions(rng, customers, products, stores)

    logger.info("Generating inventory...")
    inventory = generate_inventory(rng, products, stores)

    customers_out = customers.drop(columns=[], errors="ignore")

    stores.to_csv(RAW_FILES["stores"], index=False)
    products.to_csv(RAW_FILES["products"], index=False)
    customers_out.to_csv(RAW_FILES["customers"], index=False)
    transactions.to_csv(RAW_FILES["sales_transactions"], index=False)
    inventory.to_csv(RAW_FILES["inventory"], index=False)

    logger.info("Writing small preview slices to data/sample/...")
    stores.to_csv(os.path.join(DATA_SAMPLE_DIR, "stores_sample.csv"), index=False)
    products.head(20).to_csv(os.path.join(DATA_SAMPLE_DIR, "products_sample.csv"), index=False)
    customers_out.head(20).to_csv(os.path.join(DATA_SAMPLE_DIR, "customers_sample.csv"), index=False)
    transactions.head(50).to_csv(os.path.join(DATA_SAMPLE_DIR, "sales_transactions_sample.csv"), index=False)
    inventory.head(20).to_csv(os.path.join(DATA_SAMPLE_DIR, "inventory_sample.csv"), index=False)

    logger.info("Wrote %d stores, %d products, %d customers, %d transactions, %d inventory records",
                len(stores), len(products), len(customers_out), len(transactions), len(inventory))
    logger.info("Sample data generation complete.")


if __name__ == "__main__":
    main()
