# Power BI DAX Measure Definitions

Create these as explicit measures on the `SalesTransactions` table (or a
dedicated `_Measures` table) rather than implicit measures, so they stay
consistent across every visual and page.

## Core sales measures

```dax
Total Revenue =
SUM ( SalesTransactions[total_amount] )
```

```dax
Total Transactions =
DISTINCTCOUNT ( SalesTransactions[transaction_id] )
```

```dax
Units Sold =
SUM ( SalesTransactions[quantity] )
```

```dax
Average Order Value =
DIVIDE ( [Total Revenue], [Total Transactions] )
```

## Growth and trend

```dax
Revenue Previous Month =
CALCULATE (
    [Total Revenue],
    DATEADD ( 'Date'[Date], -1, MONTH )
)
```

```dax
Revenue Growth % =
DIVIDE ( [Total Revenue] - [Revenue Previous Month], [Revenue Previous Month] )
```

## Product measures

```dax
Top Product Revenue =
MAXX (
    VALUES ( Products[product_id] ),
    CALCULATE ( [Total Revenue] )
)
```

## Customer measures

```dax
Customer Count =
DISTINCTCOUNT ( Customers[customer_id] )
```

```dax
Customers With Orders =
CALCULATE (
    DISTINCTCOUNT ( SalesTransactions[customer_id] )
)
```

```dax
Repeat Customer Rate =
VAR CustomersWithMultipleOrders =
    CALCULATE (
        DISTINCTCOUNT ( SalesTransactions[customer_id] ),
        FILTER (
            VALUES ( SalesTransactions[customer_id] ),
            CALCULATE ( DISTINCTCOUNT ( SalesTransactions[transaction_id] ) ) > 1
        )
    )
RETURN
    DIVIDE ( CustomersWithMultipleOrders, [Customers With Orders] )
```

## Inventory measures

```dax
Inventory Turnover =
DIVIDE ( [Units Sold], AVERAGE ( Inventory[stock_on_hand] ) )
```

```dax
Low Stock Count =
CALCULATE (
    DISTINCTCOUNT ( Inventory[inventory_id] ),
    FILTER ( Inventory, Inventory[stock_on_hand] <= Inventory[reorder_level] )
)
```

## Notes

- All measures assume a Date table named `Date` is in the model (see
  `data-model.md`) for time-intelligence functions like `DATEADD`.
- `Top Product Revenue` is intended to be used alongside a Product slicer
  or in a table visual with `Products[product_name]` on rows, not as a
  standalone KPI card -- on its own it returns the max across whatever
  product context is currently filtered.
- These same definitions are mirrored in Python in `scripts/analytics.py`
  so the Flask API, the Excel workbook and Power BI all report the same
  numbers from the same underlying data.
