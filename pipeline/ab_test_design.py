"""Stage 7 - Design an A/B test for a win-back campaign, with sample sizes computed from the real data.

Question: would a win-back message to customers who bought once lift the share who order again within 90 days?
Baseline is measured from the data; no campaign effect is assumed to exist - the table shows what lift is detectable.
"""
import json
import math
import os
import sqlite3

import pandas as pd
from scipy.stats import norm

import config


def sample_size_per_arm(p1, p2, alpha=0.05, power=0.80):
    """Two-sided two-proportion z-test, equal arms."""
    za, zb = norm.ppf(1 - alpha / 2), norm.ppf(power)
    pbar = (p1 + p2) / 2
    num = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p2 - p1) ** 2)


def run_ab_test_design():
    print("[*] Stage 7: A/B test design (win-back campaign) from real baseline")
    con = sqlite3.connect(config.DB_PATH)
    o = pd.read_sql_query("""SELECT customer_unique_id, order_purchase_timestamp AS ts FROM orders_enriched
                             WHERE order_status = 'delivered' ORDER BY customer_unique_id, ts""", con, parse_dates=["ts"])
    con.close()
    g = o.groupby("customer_unique_id").ts
    first, second = g.min(), g.apply(lambda s: s.iloc[1] if len(s) > 1 else pd.NaT)
    cutoff = o.ts.max() - pd.Timedelta(days=90)
    elig = first[first <= cutoff]                      # first orders with a full 90-day follow-up window
    reorder = (second.loc[elig.index] - elig) <= pd.Timedelta(days=90)
    baseline = float(reorder.mean())
    n_elig = int(len(elig))

    rows = []
    for lift_pp in (0.25, 0.5, 1.0, 2.0):
        p2 = baseline + lift_pp / 100
        n = sample_size_per_arm(baseline, p2)
        rows.append({"absolute_lift_pp": lift_pp, "target_rate_pct": round(100 * p2, 2),
                     "n_per_arm": n, "n_total": 2 * n, "pct_of_eligible_base": round(100 * 2 * n / n_elig, 1)})
    res = {"baseline_90d_reorder_rate_pct": round(100 * baseline, 2), "eligible_customers": n_elig,
           "alpha": 0.05, "power": 0.8, "scenarios": rows}
    with open(os.path.join(config.REPORT_DIR, "ab_test_plan.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(f"    baseline 90-day reorder rate: {res['baseline_90d_reorder_rate_pct']}% (eligible customers: {n_elig:,})")
    print(pd.DataFrame(rows).to_string(index=False))
    return res


if __name__ == "__main__":
    run_ab_test_design()
