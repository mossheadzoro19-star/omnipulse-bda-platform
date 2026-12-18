# Build the Power BI report (about 45 minutes)

Needs Power BI Desktop (free, Windows). You build the report yourself; that is what lets you honestly say you used Power BI.

## 1. Generate the data
Run `python run_all.py` (or `python run_all.py 6` if the earlier stages already ran). It writes six CSV files to `data/processed/powerbi_model/`.

## 2. Import
Power BI Desktop > Get data > Text/CSV > load all six files: `fact_orders`, `fact_order_items`, `dim_date`, `dim_customer`, `dim_product`, `dim_seller`.
In Power Query check the types: `order_date` and `date` = Date, money columns = Decimal number.

## 3. Model (Model view)
Draw these relationships (many-to-one, single direction, filter flows from the "one" side):

| From (many) | To (one) |
|---|---|
| fact_orders[order_date] | dim_date[date] |
| fact_orders[customer_unique_id] | dim_customer[customer_unique_id] |
| fact_order_items[order_id] | fact_orders[order_id] |
| fact_order_items[product_id] | dim_product[product_id] |
| fact_order_items[seller_id] | dim_seller[seller_id] |

Then: select dim_date > Table tools > Mark as date table > `date`. Sort `month_name` by `month_number`.

## 4. Measures
Copy everything from `DAX_MEASURES.md`. Check the totals described at the bottom of that file.

## 5. Report pages
**Page 1: Executive overview.** Cards: Revenue, Orders, Avg Order Value, Avg Review, Late Delivery %, Repeat Rate %. Column chart: Revenue by `year_month`. Slicers: year, customer state.
**Page 2: Delivery and reviews.** Column chart: Avg Review by `Delivery Bucket` (use blue for on-time buckets, orange for late ones). Table or map: Late Delivery % and Avg Review by state. Card: Review Gap Late vs On-time.
**Page 3: Customers.** Bar: Customers by `rfm_segment`. Bar: Revenue by `rfm_segment`. Card: Repeat Rate %.
**Page 4: Products and sellers.** Bar: top 15 `category` by Revenue (Top N filter). Table: seller_state, Revenue, Orders, Late Delivery %.

Tips: one accent colour, grey for context, titles that state the finding ("Late orders score 1.7 stars lower"), no 3-D or pie charts with many slices.

## 6. Save and share
Save as `powerbi/olist_dashboard.pbix`, export each page as PNG (File > Export) into `docs/` and link them in the README. If the `.pbix` is large, commit only the screenshots plus the DAX file.

## What you can truthfully say afterwards
"Built a Power BI dashboard on a star-schema model (5 relationships, date table, 15+ DAX measures including time intelligence and a repeat-customer measure)."
