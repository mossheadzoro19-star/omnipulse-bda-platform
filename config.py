"""Shared paths for the Olist analytics project."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES = [os.path.join(BASE_DIR, "dataset", "olist"), os.path.join(BASE_DIR, "data", "archive")]
RAW_DIR = next((d for d in _CANDIDATES if os.path.exists(os.path.join(d, "olist_orders_dataset.csv"))), _CANDIDATES[0])
PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
DB_PATH = os.path.join(PROC_DIR, "olist.db")
SQL_DIR = os.path.join(BASE_DIR, "sql")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
FIG_DIR = os.path.join(REPORT_DIR, "figures")
EXPORT_DIR = os.path.join(PROC_DIR, "powerbi_exports")

for _d in (PROC_DIR, FIG_DIR, EXPORT_DIR):
    os.makedirs(_d, exist_ok=True)

RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
