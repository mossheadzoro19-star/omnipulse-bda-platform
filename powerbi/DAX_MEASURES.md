# DAX measures and calculated column

Create a table called `_Measures` (Home > Enter data, leave it empty) and add each measure below to it. Names are used in the report visuals listed in BUILD_GUIDE.md.

```dax
Revenue = SUM ( fact_order_items[price] )

Orders = DISTINCTCOUNT ( fact_orders[order_id] )

Customers = DISTINCTCOUNT ( fact_orders[customer_unique_id] )

Avg Order Value = DIVIDE ( [Revenue], [Orders] )

Freight % of Revenue = DIVIDE ( SUM ( fact_order_items[freight_value] ), [Revenue] )

Revenue Last Month = CALCULATE ( [Revenue], DATEADD ( dim_date[date], -1, MONTH ) )

MoM Growth % = DIVIDE ( [Revenue] - [Revenue Last Month], [Revenue Last Month] )

Revenue YTD = TOTALYTD ( [Revenue], dim_date[date] )

Avg Review = AVERAGE ( fact_orders[review_score] )

Avg Delivery Days = AVERAGE ( fact_orders[delivery_days] )

Late Delivery % = AVERAGE ( fact_orders[is_late] )

Bad Review % = AVERAGE ( fact_orders[is_bad_review] )

Review Gap Late vs On-time =
    CALCULATE ( [Avg Review], fact_orders[is_late] = 1 )
        - CALCULATE ( [Avg Review], fact_orders[is_late] = 0 )

Repeat Customers =
VAR PerCustomer =
    ADDCOLUMNS (
        VALUES ( fact_orders[customer_unique_id] ),
        "@orders", CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ) )
    )
RETURN
    COUNTROWS ( FILTER ( PerCustomer, [@orders] >= 2 ) )

Repeat Rate % = DIVIDE ( [Repeat Customers], [Customers] )

Category Revenue Share % =
    DIVIDE ( [Revenue], CALCULATE ( [Revenue], ALL ( dim_product[category] ) ) )

Category Rank = RANKX ( ALL ( dim_product[category] ), [Revenue] )
```

Calculated column on `fact_orders` (Table tools > New column):

```dax
Delivery Bucket =
SWITCH (
    TRUE (),
    ISBLANK ( fact_orders[delay_days] ), "Unknown",
    fact_orders[delay_days] <= -7, "1. 7+ days early",
    fact_orders[delay_days] <= 0,  "2. 0-7 days early",
    fact_orders[delay_days] <= 3,  "3. 1-3 days late",
    fact_orders[delay_days] <= 7,  "4. 4-7 days late",
    "5. 7+ days late"
)
```

## Check your numbers
With no filters, the report should show **Revenue R$13,221,498** and **Orders 96,478**. If it does not, a relationship is wrong. The same totals appear in the Streamlit dashboard and in the SQL results.
