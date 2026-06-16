# Power BI Data Model

## Tables

Import the following CSVs from the `powerbi/` folder (or the equivalent
tables from `data/processed/retail_sales.db`):

| Table | Source file | Role |
|---|---|---|
| Customers | `sample-customers.csv` | Dimension |
| Products | `sample-products.csv` | Dimension |
| Stores | `sample-stores.csv` | Dimension |
| SalesTransactions | `sample-sales-transactions.csv` | Fact |
| Inventory | `sample-inventory.csv` | Fact (snapshot) |
| SalesSummary | `sample-sales-summary.csv` | Pre-aggregated monthly fact (optional, for fast Executive Overview cards) |

## Recommended schema: star schema

```
                Customers
                    |
                    | 1:*
                    |
Products --*:1-- SalesTransactions --*:1-- Stores
                    |
                    | *:1 (on product_id + store_id)
                    |
                Inventory
```

`SalesTransactions` is the central fact table. `Customers`, `Products` and
`Stores` are dimensions joined to it on their respective ID columns.
`Inventory` is a separate fact table (current stock snapshot, not
transactional) that shares the `Products` and `Stores` dimensions.

## Table relationships

| From | To | Cardinality | Cross-filter direction |
|---|---|---|---|
| SalesTransactions.customer_id | Customers.customer_id | Many-to-one | Single |
| SalesTransactions.product_id  | Products.product_id   | Many-to-one | Single |
| SalesTransactions.store_id    | Stores.store_id       | Many-to-one | Single |
| Inventory.product_id          | Products.product_id   | Many-to-one | Single |
| Inventory.store_id            | Stores.store_id       | Many-to-one | Single |

Keep all relationships **single-direction** (dimension -> fact) to avoid
ambiguous filter paths. Do not mark `Inventory` and `SalesTransactions` as
related to each other directly -- they only share dimensions.

## Date table

Create a calculated Date table (or use Power Query's "New Source > Blank
Query" with `CALENDAR(MIN(SalesTransactions[transaction_date]),
MAX(SalesTransactions[transaction_date]))`) and mark it as the official
Date table in Model view. Relate `Date[Date]` to
`SalesTransactions[transaction_date]` (many-to-one, single direction).
This enables built-in time-intelligence DAX functions such as
`SAMEPERIODLASTYEAR` and `DATESINPERIOD`.

## Column type notes

- `transaction_date`, `signup_date`, `last_restock_date`: set data type to **Date**.
- `unit_price`, `discount`, `total_amount`, `stock_on_hand`, `reorder_level`: set to **Decimal Number** / **Whole Number** as appropriate.
- `customer_id`, `product_id`, `store_id`, `transaction_id`, `inventory_id`: set to **Text** even though they look numeric, since they are identifiers, not measures.
