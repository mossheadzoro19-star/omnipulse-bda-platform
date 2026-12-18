"""Stage 2 - Run every query in sql/*.sql against the SQLite database and save the results."""
import glob
import os
import sqlite3
import time

import pandas as pd

import config


def run_query_file(con, path):
    with open(path, encoding="utf-8") as f:
        sql = f.read()
    return pd.read_sql_query(sql, con)


def run_sql_analytics(verbose=True):
    print("[*] Stage 2: SQL analytics (CTEs, joins, window functions)")
    con = sqlite3.connect(config.DB_PATH)
    results = {}
    for path in sorted(glob.glob(os.path.join(config.SQL_DIR, "*.sql"))):
        name = os.path.splitext(os.path.basename(path))[0]
        t0 = time.time()
        df = run_query_file(con, path)
        out = os.path.join(config.PROC_DIR, f"sql_{name}.csv")
        df.to_csv(out, index=False)
        df.to_csv(os.path.join(config.EXPORT_DIR, f"{name}.csv"), index=False)
        results[name] = df
        print(f"    {name:<34} {len(df):>4} rows  {time.time() - t0:5.2f}s")
        if verbose and len(df) <= 12:
            print("      " + df.head(4).to_string(index=False).replace("\n", "\n      "))
    con.close()
    return results


if __name__ == "__main__":
    run_sql_analytics()
