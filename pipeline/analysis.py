"""Stage 3 - Statistical tests, RFM segmentation and the business charts.

Outputs: reports/stats_results.json, data/processed/rfm_segments.csv, reports/figures/*.png
"""
import json
import os
import sqlite3

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

import config
from pipeline import style

style.apply()
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402


def load_orders():
    con = sqlite3.connect(config.DB_PATH)
    df = pd.read_sql_query("SELECT * FROM orders_enriched", con,
                           parse_dates=["order_purchase_timestamp", "order_delivered_customer_date",
                                        "order_estimated_delivery_date"])
    con.close()
    return df


def read_sql_result(name):
    return pd.read_csv(os.path.join(config.PROC_DIR, f"sql_{name}.csv"))


def save(fig, name):
    path = os.path.join(config.FIG_DIR, name)
    fig.savefig(path)
    plt.close(fig)
    print(f"    saved reports/figures/{name}")


# ----------------------------------------------------------------------------- statistics
def fmt_p(p):
    return "<1e-300" if p < 1e-300 else float(f"{p:.3g}")


def bootstrap_ci(a, b, n=2000, seed=7):
    rng = np.random.default_rng(seed)
    diffs = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)]
    return np.percentile(diffs, [2.5, 97.5])


def run_statistics(df):
    d = df[(df.order_status == "delivered") & df.is_late.notna() & df.review_score.notna()].copy()
    late, ontime = d[d.is_late == 1].review_score.to_numpy(), d[d.is_late == 0].review_score.to_numpy()
    res = {"n_orders_tested": int(len(d)), "n_late": int(len(late)), "n_on_time": int(len(ontime))}

    # Test 1: review score, late vs on-time (ordinal data -> Mann-Whitney U, not a t-test)
    u, p = stats.mannwhitneyu(late, ontime, alternative="two-sided")
    cliffs = 2 * u / (len(late) * len(ontime)) - 1          # rank-biserial / Cliff's delta (negative = late is worse)
    lo, hi = bootstrap_ci(late, ontime)
    res["test_1_review_score_late_vs_ontime"] = {
        "method": "Mann-Whitney U (two-sided) + bootstrap CI on mean difference",
        "mean_late": round(float(late.mean()), 3), "mean_on_time": round(float(ontime.mean()), 3),
        "mean_difference": round(float(late.mean() - ontime.mean()), 3),
        "ci95_mean_difference": [round(float(lo), 3), round(float(hi), 3)],
        "p_value": fmt_p(float(p)), "cliffs_delta": round(float(cliffs), 3)}

    # Test 2: share of 1-2 star reviews, two-proportion z-test
    x1, n1 = int((late <= 2).sum()), len(late)
    x2, n2 = int((ontime <= 2).sum()), len(ontime)
    p1, p2 = x1 / n1, x2 / n2
    pool = (x1 + x2) / (n1 + n2)
    z = (p1 - p2) / np.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    res["test_2_bad_review_rate"] = {
        "method": "two-proportion z-test", "pct_bad_late": round(100 * p1, 1), "pct_bad_on_time": round(100 * p2, 1),
        "difference_pct_points": round(100 * (p1 - p2), 1),
        "ci95_difference_pct_points": [round(float(100 * (p1 - p2 - 1.96 * se)), 1), round(float(100 * (p1 - p2 + 1.96 * se)), 1)],
        "z": round(float(z), 1), "p_value": fmt_p(float(2 * stats.norm.sf(abs(z))))}

    # Test 3: is lateness independent of customer state? (chi-square, 8 biggest states)
    top = d.customer_state.value_counts().head(8).index
    ct = pd.crosstab(d[d.customer_state.isin(top)].customer_state, d[d.customer_state.isin(top)].is_late)
    chi2, p3, dof, _ = stats.chi2_contingency(ct)
    cramers_v = np.sqrt(chi2 / (ct.to_numpy().sum() * (min(ct.shape) - 1)))
    res["test_3_late_rate_by_state"] = {"method": "chi-square test of independence (top 8 states)",
                                        "chi2": round(float(chi2), 1), "dof": int(dof), "p_value": fmt_p(float(p3)),
                                        "cramers_v": round(float(cramers_v), 3)}

    # Test 4: do bigger freight shares go with lower scores? (Spearman)
    f = d[(d.items_value > 0) & d.freight_value.notna()]
    rho, p4 = stats.spearmanr(f.freight_value / f.items_value, f.review_score)
    res["test_4_freight_ratio_vs_review"] = {"method": "Spearman rank correlation", "rho": round(float(rho), 3),
                                             "p_value": fmt_p(float(p4)), "n": int(len(f))}
    with open(os.path.join(config.REPORT_DIR, "stats_results.json"), "w") as fh:
        json.dump(res, fh, indent=2)
    for k, v in res.items():
        if isinstance(v, dict):
            print(f"    {k}: {v}")
    return res


# ----------------------------------------------------------------------------- RFM
def run_rfm(df):
    d = df[df.order_status == "delivered"].dropna(subset=["items_value"])
    snap = d.order_purchase_timestamp.max() + pd.Timedelta(days=1)
    rfm = d.groupby("customer_unique_id").agg(
        recency_days=("order_purchase_timestamp", lambda s: (snap - s.max()).days),
        frequency=("order_id", "nunique"), monetary=("items_value", "sum")).reset_index()
    rfm["R"] = pd.qcut(rfm.recency_days, 5, labels=[5, 4, 3, 2, 1]).astype(int)          # 5 = most recent
    rfm["M"] = pd.qcut(rfm.monetary.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

    def segment(r):
        if r.frequency >= 2:
            return "Repeat buyers"
        if r.R >= 4 and r.M >= 4:
            return "Recent high-value"
        if r.R >= 4:
            return "Recent low/mid-value"
        if r.R <= 2 and r.M >= 4:
            return "At-risk high-value"
        if r.R <= 2:
            return "Lapsed low/mid-value"
        return "Middle"
    rfm["segment"] = rfm.apply(segment, axis=1)

    # data-driven cross-check: K-Means on log-scaled R, F, M
    X = StandardScaler().fit_transform(np.column_stack([np.log1p(rfm.recency_days), np.minimum(rfm.frequency, 4),
                                                         np.log1p(rfm.monetary)]))
    sample = np.random.default_rng(1).choice(len(X), 10000, replace=False)
    sil = {k: round(float(silhouette_score(X[sample], KMeans(k, n_init=5, random_state=1).fit_predict(X[sample]))), 3)
           for k in range(2, 7)}
    rfm["kmeans_cluster"] = KMeans(4, n_init=10, random_state=1).fit_predict(X)
    rfm.to_csv(os.path.join(config.PROC_DIR, "rfm_segments.csv"), index=False)
    rfm.to_csv(os.path.join(config.EXPORT_DIR, "rfm_segments.csv"), index=False)
    summary = rfm.groupby("segment").agg(customers=("customer_unique_id", "count"), revenue=("monetary", "sum"),
                                         avg_spend=("monetary", "mean"), avg_recency=("recency_days", "mean")
                                         ).sort_values("revenue", ascending=False).round(1)
    summary["pct_customers"] = (100 * summary.customers / summary.customers.sum()).round(1)
    summary["pct_revenue"] = (100 * summary.revenue / summary.revenue.sum()).round(1)
    summary.to_csv(os.path.join(config.PROC_DIR, "rfm_summary.csv"))
    print(f"    RFM segments:\n{summary.to_string()}")
    print(f"    K-Means silhouette (k=2..6, 10k sample): {sil}")
    return rfm, summary, sil


# ----------------------------------------------------------------------------- charts
def chart_revenue(m):
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.bar(m.month, m.revenue, color=style.BLUE, width=0.7)
    ax.plot(m.month, m.revenue_3m_avg, color=style.INK, lw=2, marker="o", ms=4)
    ax.annotate("3-month average", (1, m.revenue_3m_avg.iloc[1]), xytext=(-0.4, 520000), fontsize=9, color=style.INK,
                arrowprops=dict(arrowstyle="-", color=style.MUTED))
    i = int(m.revenue.idxmax())
    ax.set_ylim(0, 1.18e6)
    ax.annotate(f"Nov 2017 peak: {style.money(m.revenue[i]).replace('$', chr(92) + '$')}  (+{m.mom_growth_pct[i]:.0f}% vs Oct, Black Friday)",
                (i, m.revenue[i]), xytext=(i - 10.5, 1.1e6), fontsize=9, color=style.INK,
                arrowprops=dict(arrowstyle="-", color=style.MUTED))
    ax.set_xticks(range(len(m)))
    ax.set_xticklabels(m.month, rotation=60, ha="right")
    ax.yaxis.set_major_formatter(FuncFormatter(style.money))
    ax.set_title("Monthly revenue grew from R\\$0.1M (Jan 2017) to R\\$0.9M+ in 2018, then flattened")
    ax.grid(axis="x", visible=False)
    save(fig, "01_monthly_revenue.png")


def chart_pareto(c):
    t = c.head(15)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(t.category, t.revenue, color=style.BLUE, width=0.7)
    ax.set_xticks(range(len(t)))
    ax.set_xticklabels(t.category.str.replace("_", " "), rotation=45, ha="right")
    ax.yaxis.set_major_formatter(FuncFormatter(style.money))
    n80 = int((c.cumulative_share_pct < 80).sum() + 1)
    ax.text(0.99, 0.95, f"{n80} of {len(c)} categories\nmake up 80% of revenue", transform=ax.transAxes, ha="right",
            va="top", fontsize=10, color=style.INK)
    ax.set_title("Revenue is concentrated: top 15 categories")
    ax.grid(axis="x", visible=False)
    save(fig, "02_category_revenue.png")
    return n80


def chart_delivery(b):
    fig, ax = plt.subplots(figsize=(9, 4.6))
    colors = [style.BLUE, style.BLUE, style.ORANGE, style.ORANGE, style.ORANGE]
    bars = ax.bar(range(len(b)), b.avg_review, color=colors, width=0.62)
    for r, (v, p) in zip(bars, zip(b.avg_review, b.pct_1_2_star)):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.06, f"{v:.2f}", ha="center", fontsize=10, color=style.INK, fontweight="bold")
        ax.text(r.get_x() + r.get_width() / 2, 0.18, f"{p:.0f}% give\n1-2 stars", ha="center", fontsize=8.5, color="white")
    ax.set_xticks(range(len(b)))
    ax.set_xticklabels([s[3:] for s in b.delivery_vs_promise], rotation=0, fontsize=9)
    ax.set_ylim(0, 5)
    ax.set_ylabel("Average review score (1-5)")
    ax.set_title("Orders delivered over a week late average 1.7 stars, versus 4.3 for early ones")
    ax.grid(axis="x", visible=False)
    save(fig, "03_delivery_vs_review.png")


def chart_cohort(c):
    p = c.pivot(index="cohort_month", columns="months_since", values="retention_pct")
    fig, ax = plt.subplots(figsize=(8, 5.4))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("blue", style.BLUE_RAMP)
    im = ax.imshow(p.iloc[:, 1:], cmap=cmap, aspect="auto", vmin=0, vmax=0.75)
    ax.set_xticks(range(p.shape[1] - 1))
    ax.set_xticklabels(p.columns[1:])
    ax.set_yticks(range(len(p)))
    ax.set_yticklabels(p.index)
    for i in range(p.shape[0]):
        for j in range(1, p.shape[1]):
            v = p.iloc[i, j]
            if np.isnan(v):
                continue
            ax.text(j - 1, i, f"{v:.2f}", ha="center", va="center", fontsize=7.5,
                    color="white" if v > 0.5 else style.INK)
    ax.set_xlabel("Months after first purchase  (cell = % of the cohort that ordered again)")
    ax.set_title("Cohort retention: under 1% of customers order again in any later month")
    ax.grid(False)
    save(fig, "04_cohort_retention.png")


def chart_deciles(dec, repeat):
    fig, ax = plt.subplots(figsize=(9, 4.4))
    colors = [style.BLUE if d == 1 else style.GREY for d in dec.decile]
    ax.bar(dec.decile, dec.pct_of_revenue, color=colors, width=0.7)
    for x, v in zip(dec.decile, dec.pct_of_revenue):
        ax.text(x, v + 0.8, f"{v:.0f}%", ha="center", fontsize=9, color=style.INK)
    ax.set_xticks(dec.decile)
    ax.set_xlabel("Customer spend decile (1 = top 10% of customers)")
    ax.set_ylabel("Share of revenue (%)")
    one = float(repeat.loc[repeat.orders_placed.astype(str) == "1", "pct_of_customers"].iloc[0])
    ax.set_title(f"Top 10% of customers = {dec.pct_of_revenue.iloc[0]:.0f}% of revenue; {one:.0f}% buy only once")
    ax.grid(axis="x", visible=False)
    save(fig, "05_customer_value.png")


def chart_states(s):
    t = s.head(12)
    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    ax.scatter(t.late_rate_pct, t.avg_review, s=t.orders / 40, color=style.BLUE, alpha=0.85, edgecolor="white", lw=1.5)
    for r in t.itertuples():
        ax.annotate(r.customer_state, (r.late_rate_pct, r.avg_review), xytext=(7, 5), textcoords="offset points",
                    fontsize=9, color=style.INK)
    ax.set_xlabel("Late-delivery rate (%)")
    ax.set_ylabel("Average review score")
    ax.set_title("Among the 12 biggest states, more late deliveries go with lower reviews")
    save(fig, "06_state_late_vs_review.png")


def chart_rfm(summary):
    s = summary.sort_values("revenue")
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=True)
    axes[0].barh(s.index, s.pct_customers, color=style.GREY, height=0.62)
    axes[1].barh(s.index, s.pct_revenue, color=style.BLUE, height=0.62)
    for ax, col, t in ((axes[0], "pct_customers", "% of customers"), (axes[1], "pct_revenue", "% of revenue")):
        for y, v in enumerate(s[col]):
            ax.text(v + 0.6, y, f"{v:.0f}%", va="center", fontsize=9, color=style.INK)
        ax.set_title(t, fontsize=11)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, max(s[col]) * 1.18)
    fig.suptitle("RFM segments: who the customers are and what they are worth", x=0.01, y=1.04, ha="left",
                 fontsize=13, fontweight="bold")
    save(fig, "07_rfm_segments.png")


def run_analysis():
    print("[*] Stage 3: statistical tests, RFM segmentation, charts")
    df = load_orders()
    stats_res = run_statistics(df)
    rfm, rfm_summary, sil = run_rfm(df)
    print("    drawing charts")
    chart_revenue(read_sql_result("01_monthly_revenue_mom"))
    cat = read_sql_result("02_category_ranking_pareto")
    n80 = chart_pareto(cat)
    chart_delivery(read_sql_result("06_delivery_vs_review"))
    chart_cohort(read_sql_result("05_cohort_retention"))
    chart_deciles(read_sql_result("09_customer_value_deciles"), read_sql_result("04_repeat_purchase"))
    chart_states(read_sql_result("08_state_performance"))
    chart_rfm(rfm_summary)
    return {"stats": stats_res, "rfm_summary": rfm_summary, "silhouette": sil, "n_cat_80": n80}


if __name__ == "__main__":
    run_analysis()
