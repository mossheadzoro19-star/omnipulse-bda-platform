"""Stage 5 - run two Hadoop-Streaming-style MapReduce jobs locally on the real Olist data, then
RECONCILE the results with the SQL layer (proof that both engines agree), and compare CSV vs Parquet storage.

Pipeline per job:  map (subprocess)  ->  shuffle & sort by key  ->  reduce (subprocess)
The same mapper/reducer scripts run unchanged on a Hadoop cluster via the hadoop-streaming jar."""
import os
import sqlite3
import subprocess
import sys
import time

import pandas as pd

import config

HERE = os.path.dirname(os.path.abspath(__file__))


def build_flat_file():
    con = sqlite3.connect(config.DB_PATH)
    q = """SELECT oi.order_id, o.order_status, p.category, s.seller_state, c.customer_state, oi.price, oi.freight_value
           FROM order_items oi
           JOIN orders o ON o.order_id = oi.order_id
           JOIN customers c ON c.customer_id = o.customer_id
           JOIN sellers s ON s.seller_id = oi.seller_id
           JOIN products p ON p.product_id = oi.product_id"""
    df = pd.read_sql_query(q, con)
    con.close()
    path = os.path.join(config.PROC_DIR, "order_items_flat.csv")
    df.to_csv(path, index=False)
    df.to_parquet(os.path.join(config.PROC_DIR, "order_items_flat.parquet"), index=False, compression="snappy")
    return path, df


def run_job(name, mapper, reducer, input_csv):
    t0 = time.time()
    with open(input_csv, "r", encoding="utf-8") as fin:
        m = subprocess.run([sys.executable, os.path.join(HERE, mapper)], stdin=fin, capture_output=True,
                           text=True, encoding="utf-8", check=True)
    map_lines = [l for l in m.stdout.splitlines() if l.strip()]
    t_map = time.time() - t0
    map_lines.sort()                                    # shuffle & sort by key, as the Hadoop framework does
    r = subprocess.run([sys.executable, os.path.join(HERE, reducer)], input="\n".join(map_lines) + "\n",
                       capture_output=True, text=True, encoding="utf-8", check=True)
    out = pd.DataFrame([l.split("\t") for l in r.stdout.splitlines()], columns=["key", "value"])
    out[["revenue", "freight", "items"]] = out.value.str.split(",", expand=True).astype(float)
    out = out.drop(columns="value")
    print(f"    {name}: {len(map_lines):,} map outputs -> {len(out)} reduced keys "
          f"(map {t_map:.1f}s, total {time.time() - t0:.1f}s)")
    return out


def run_mapreduce():
    print("[*] Stage 5: MapReduce jobs on real data + SQL reconciliation + Parquet")
    path, flat = build_flat_file()
    j1 = run_job("job 1 revenue by category", "mapper_category.py", "reducer_category.py", path)
    j2 = run_job("job 2 revenue by shipping lane", "mapper_state.py", "reducer_state.py", path)
    j1.sort_values("revenue", ascending=False).to_csv(os.path.join(config.PROC_DIR, "mapreduce_category_revenue.csv"), index=False)
    j2.sort_values("revenue", ascending=False).to_csv(os.path.join(config.PROC_DIR, "mapreduce_shipping_lanes.csv"), index=False)

    # reconcile against the SQL result (Q2): the two independent engines must agree to the cent
    sql = pd.read_csv(os.path.join(config.PROC_DIR, "sql_02_category_ranking_pareto.csv")).set_index("category")
    mr = j1.set_index("key")
    diff = (mr.revenue.reindex(sql.index) - sql.revenue).abs().max()
    total_mr, total_sql = mr.revenue.sum(), sql.revenue.sum()
    status = "MATCH" if diff < 0.05 and abs(total_mr - total_sql) < 0.05 else "MISMATCH"
    print(f"    reconciliation MapReduce vs SQL: max per-category difference R${diff:.2f}, "
          f"totals R${total_mr:,.2f} vs R${total_sql:,.2f} -> {status}")
    assert status == "MATCH", "MapReduce and SQL results disagree"

    csv_mb = os.path.getsize(path) / 1e6
    pq_mb = os.path.getsize(os.path.join(config.PROC_DIR, "order_items_flat.parquet")) / 1e6
    print(f"    storage: order_items_flat CSV {csv_mb:.1f} MB vs Parquet(Snappy) {pq_mb:.1f} MB "
          f"({100 * (1 - pq_mb / csv_mb):.0f}% smaller)")
    return {"csv_mb": round(csv_mb, 1), "parquet_mb": round(pq_mb, 1), "reconciliation": status}


if __name__ == "__main__":
    run_mapreduce()
