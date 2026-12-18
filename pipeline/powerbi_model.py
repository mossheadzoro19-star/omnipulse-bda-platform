"""Stage 6 - Export a clean star schema for Power BI (CSV files, one per table).

fact_orders       one row per order (delivered orders only, with delivery and review measures)
fact_order_items  one row per item sold (price, freight, product, seller)
dim_date          calendar table (required for time intelligence in DAX)
dim_customer      one row per real customer (customer_unique_id)
dim_product       product with English category
dim_seller        seller with state
"""
import os
import sqlite3

import pandas as pd

import config

OUT = os.path.join(config.PROC_DIR, "powerbi_model")


def run_powerbi_model():
    print("[*] Stage 6: Power BI star-schema export")
    os.makedirs(OUT, exist_ok=True)
    con = sqlite3.connect(config.DB_PATH)

    orders = pd.read_sql_query("SELECT * FROM orders_enriched WHERE order_status = 'delivered'", con,
                               parse_dates=["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"])
    orders["order_date"] = orders.order_purchase_timestamp.dt.normalize()
    fact_orders = orders[["order_id", "customer_unique_id", "order_date", "customer_state", "n_items", "items_value",
                          "freight_value", "payment_value", "payment_type", "installments", "review_score",
                          "delivery_days", "delay_days", "is_late"]].copy()
    fact_orders["is_bad_review"] = (fact_orders.review_score <= 2).astype("Int64").where(fact_orders.review_score.notna())
    fact_orders["order_date"] = fact_orders.order_date.dt.strftime("%Y-%m-%d")
    fact_orders.to_csv(os.path.join(OUT, "fact_orders.csv"), index=False)

    items = pd.read_sql_query(
        """SELECT oi.order_id, oi.order_item_id, oi.product_id, oi.seller_id, oi.price, oi.freight_value
           FROM order_items oi JOIN orders o ON o.order_id = oi.order_id WHERE o.order_status = 'delivered'""", con)
    items.to_csv(os.path.join(OUT, "fact_order_items.csv"), index=False)

    d = pd.date_range(orders.order_date.min(), orders.order_date.max(), freq="D")
    dim_date = pd.DataFrame({"date": d})
    dim_date["year"] = d.year
    dim_date["month_number"] = d.month
    dim_date["month_name"] = d.strftime("%b")
    dim_date["year_month"] = d.strftime("%Y-%m")
    dim_date["quarter"] = "Q" + d.quarter.astype(str)
    dim_date["weekday"] = d.strftime("%a")
    dim_date["date"] = dim_date["date"].dt.strftime("%Y-%m-%d")
    dim_date.to_csv(os.path.join(OUT, "dim_date.csv"), index=False)

    cust = pd.read_sql_query(
        """SELECT customer_unique_id, MAX(customer_state) AS state, MAX(customer_city) AS city
           FROM customers GROUP BY customer_unique_id""", con)
    rfm_path = os.path.join(config.PROC_DIR, "rfm_segments.csv")
    if os.path.exists(rfm_path):
        rfm = pd.read_csv(rfm_path)
        key = "customer_unique_id" if "customer_unique_id" in rfm.columns else rfm.columns[0]
        seg = "segment" if "segment" in rfm.columns else None
        if seg:
            cust = cust.merge(rfm[[key, seg]].rename(columns={key: "customer_unique_id", seg: "rfm_segment"}),
                              on="customer_unique_id", how="left")
    cust.to_csv(os.path.join(OUT, "dim_customer.csv"), index=False)

    pd.read_sql_query("SELECT product_id, COALESCE(category, 'unknown') AS category, product_weight_g, product_photos_qty FROM products", con) \
        .to_csv(os.path.join(OUT, "dim_product.csv"), index=False)
    pd.read_sql_query("SELECT seller_id, seller_city, seller_state FROM sellers", con) \
        .to_csv(os.path.join(OUT, "dim_seller.csv"), index=False)
    con.close()
    for f in sorted(os.listdir(OUT)):
        n = sum(1 for _ in open(os.path.join(OUT, f), encoding="utf-8")) - 1
        print(f"    {f:<22} {n:>8,} rows")


if __name__ == "__main__":
    run_powerbi_model()
