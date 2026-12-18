"""
OmniPulse Big Data Analytics: Data Ingestion & Enrichment

Produces data/raw/ecommerce_transactions.csv with 31 columns:
  * the first 9 columns follow the public Kaggle "eCommerce behavior data from
    multi category store" schema (event_time, event_type, product_id,
    category_id, category_code, brand, price, user_id, user_session)
  * 22 enterprise columns are added (customer, payment, delivery, fraud ...)

Two modes, chosen automatically:
  1. Kaggle mode   - if dataset/2019-Oct.csv exists, its first N rows are used.
  2. Synthetic mode - otherwise a seeded generator builds the same schema from
     scratch, so the project runs anywhere with no download and no big files.

Usage:
    python data_generator.py            # 125,000 rows
    python data_generator.py 500000     # custom row count
"""

import os
import sys
import time

import numpy as np
import pandas as pd

SEED = 42

CATEGORIES = {
    "electronics.smartphone": (150, 1200), "electronics.audio.headphone": (20, 350),
    "electronics.video.tv": (200, 1800), "electronics.clocks": (25, 400),
    "computers.notebook": (350, 2400), "computers.desktop": (300, 1800),
    "computers.peripherals.mouse": (8, 90), "appliances.kitchen.refrigerator": (300, 1500),
    "appliances.kitchen.washer": (250, 900), "appliances.environment.vacuum": (60, 600),
    "apparel.shoes": (25, 220), "apparel.shirt": (10, 90), "apparel.jacket": (40, 300),
    "furniture.living_room.sofa": (180, 1400), "furniture.bedroom.bed": (120, 1100),
    "sport.bicycle": (120, 1500), "kids.toys": (6, 120), "auto.accessories.player": (30, 260),
    "construction.tools.drill": (25, 280), "stationery.cartrige": (5, 60),
    "accessories.bag": (15, 250), "medicine.tools.tonometer": (15, 120),
    "": (5, 200),  # uncategorised products (as in the real dataset)
}
CAT_WEIGHTS = np.array([9, 6, 3, 3, 4, 2, 5, 3, 2, 3, 6, 5, 3, 2, 1.5, 2, 4, 2, 2, 3, 3, 1, 8], dtype=float)
BRANDS = ["samsung", "apple", "xiaomi", "huawei", "lg", "sony", "lenovo", "asus", "acer", "hp",
          "bosch", "philips", "nike", "adidas", "puma", "dell", "canon", "indesit", "artel", "oppo", ""]
BRAND_WEIGHTS = np.array([10, 9, 8, 4, 5, 4, 4, 4, 3, 3, 4, 3, 4, 3, 2, 3, 2, 2, 3, 2, 14], dtype=float)


def _enrich(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Add the 22 enterprise columns (same logic for Kaggle and synthetic input)."""
    n = len(df)
    df["Transaction_ID"] = df["user_session"]
    df["Customer_ID"] = "CUST_" + df["user_id"].astype(str)
    df["Customer_Age"] = rng.integers(18, 65, size=n)
    df["Customer_Gender"] = rng.choice(["Male", "Female"], size=n)
    df["Customer_Region"] = rng.choice(
        ["North America", "Europe", "Asia-Pacific", "Latin America", "Middle East & Africa"], size=n)
    df["Country"] = rng.choice(
        ["USA", "Canada", "UK", "Germany", "France", "Japan", "Australia", "India", "Brazil"], size=n)
    df["Product_Category"] = df["category_code"].fillna("general").replace("", "general")
    df["Sub_Category"] = df["brand"].fillna("unbranded").replace("", "unbranded")
    df["Product_ID"] = df["product_id"]
    df["Order_Date"] = df["event_time"]
    df["Unit_Price"] = df["price"]
    df["Quantity"] = 1
    df["Discount_Percent"] = np.round(rng.uniform(0.0, 0.2, size=n), 2)
    df["Shipping_Cost"] = np.round(rng.uniform(5.0, 25.0, size=n), 2)
    df["Total_Amount"] = df["price"]
    df["Payment_Method"] = rng.choice(
        ["Credit Card", "PayPal", "Debit Card", "UPI / Digital Wallet", "Cash on Delivery"], size=n)
    df["Device_Channel"] = rng.choice(
        ["Mobile App (Android)", "Mobile App (iOS)", "Web Desktop", "Mobile Web", "Tablet"], size=n)
    df["Order_Priority"] = rng.choice(["Standard", "Express Same-Day", "Next-Day"], size=n, p=[0.7, 0.2, 0.1])
    df["Delivery_Status"] = rng.choice(
        ["Delivered", "Shipped", "Processing", "Returned"], size=n, p=[0.70, 0.15, 0.10, 0.05])
    df["Customer_Rating"] = np.round(rng.uniform(1.0, 5.0, size=n), 1)
    df["Session_Duration_Min"] = np.round(rng.uniform(1.0, 45.0, size=n), 1)

    is_purchase = (df["event_type"] == "purchase").to_numpy()
    fraud = np.zeros(n, dtype=np.int8)
    k = int(is_purchase.sum())
    if k:
        fraud[is_purchase] = rng.choice([0, 1], size=k, p=[0.98, 0.02])
    df["Is_Fraudulent"] = fraud
    return df


def _synthetic_base(num_records: int, rng: np.random.Generator) -> pd.DataFrame:
    """Build the 9 Kaggle-schema columns from scratch."""
    n = num_records
    cats = list(CATEGORIES.keys())
    n_products = 4000
    prod_cat = rng.choice(len(cats), size=n_products, p=CAT_WEIGHTS / CAT_WEIGHTS.sum())
    prod_brand = rng.choice(len(BRANDS), size=n_products, p=BRAND_WEIGHTS / BRAND_WEIGHTS.sum())
    lo = np.array([CATEGORIES[cats[c]][0] for c in prod_cat], dtype=float)
    hi = np.array([CATEGORIES[cats[c]][1] for c in prod_cat], dtype=float)
    prod_price = np.round(np.exp(rng.uniform(np.log(lo), np.log(hi))), 2)
    prod_id = rng.integers(1_000_000, 60_000_000, size=n_products)

    # Zipf-like product popularity
    pop = 1.0 / np.arange(1, n_products + 1) ** 0.8
    pidx = rng.choice(n_products, size=n, p=pop / pop.sum())

    # Timestamps: Oct 1 - Nov 30 2019, more traffic in the evening, sorted ascending
    start = pd.Timestamp("2019-10-01").value // 10**9
    span = 61 * 86400
    secs = np.sort(rng.integers(0, span, size=n))
    hour_bias = rng.random(n) < 0.35
    secs = np.where(hour_bias, (secs // 86400) * 86400 + rng.integers(17 * 3600, 22 * 3600, size=n), secs)
    secs = np.sort(secs)
    event_time = pd.to_datetime(start + secs, unit="s").strftime("%Y-%m-%d %H:%M:%S")

    # Behavioural signal: cheaper items, evening hours and known brands convert better.
    # (Synthetic data - this makes the ML stage learn something real instead of noise.)
    price_row = prod_price[pidx]
    hour = (secs % 86400) // 3600
    brand_known = (np.array(BRANDS)[prod_brand][pidx] != "").astype(float)
    logit = -2.3 - 0.75 * np.log(price_row / 100.0) + 0.45 * ((hour >= 17) & (hour <= 22)) + 0.35 * brand_known
    p_purchase = 1.0 / (1.0 + np.exp(-logit))
    p_cart = np.clip(0.55 * p_purchase + 0.03, 0, 0.5)
    u = rng.random(n)
    event_type = np.where(u < p_purchase, "purchase", np.where(u < p_purchase + p_cart, "cart", "view"))

    # Users: repeat customers; sessions are user + time bucket
    n_users = max(2000, n // 12)
    user_id = rng.integers(500_000_000, 600_000_000, size=n_users)[
        np.minimum((rng.pareto(1.6, size=n) * n_users / 12).astype(int), n_users - 1)]
    session_bucket = secs // 1800
    mixed = (user_id.astype(np.int64) * 2654435761 + session_bucket.astype(np.int64) * 40503) % (16 ** 12)
    user_session = np.array([f"{m:012x}-{b:08x}" for m, b in zip(mixed, session_bucket % (16 ** 8))])

    cat_code = np.array([cats[c] for c in prod_cat])[pidx]
    return pd.DataFrame({
        "event_time": event_time,
        "event_type": event_type,
        "product_id": prod_id[pidx],
        "category_id": 2_053_000_000_000_000_000 + (prod_cat[pidx].astype(np.int64) * 1_000_000_007),
        "category_code": cat_code,
        "brand": np.array(BRANDS)[prod_brand][pidx],
        "price": prod_price[pidx],
        "user_id": user_id,
        "user_session": user_session,
    })


def generate_ecommerce_dataset(num_records: int = 125000, output_path: str = None) -> str:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    if output_path is None:
        output_path = os.path.join(base_dir, "data", "raw", "ecommerce_transactions.csv")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    t0 = time.time()
    rng = np.random.default_rng(SEED)
    kaggle = os.path.join(base_dir, "dataset", "2019-Oct.csv")

    if os.path.exists(kaggle):
        print(f"[*] Kaggle mode: reading first {num_records:,} rows of {kaggle}")
        df = pd.read_csv(kaggle, nrows=num_records)
    else:
        print(f"[*] Synthetic mode: generating {num_records:,} Kaggle-style events (seed={SEED}) - no download needed")
        df = _synthetic_base(num_records, rng)

    df = _enrich(df, rng)
    df.to_csv(output_path, index=False)

    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"[+] Dataset ready: {output_path}")
    print(f"[+] Records: {len(df):,} | Columns: {df.shape[1]} | Size: {size_mb:.2f} MB | {time.time() - t0:.1f}s")
    return output_path


if __name__ == "__main__":
    records = int(sys.argv[1]) if len(sys.argv) > 1 else 125000
    generate_ecommerce_dataset(num_records=records)
