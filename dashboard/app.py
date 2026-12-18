"""Olist e-commerce analytics dashboard (Streamlit). Run `python run_all.py` first, then:
    streamlit run dashboard/app.py
"""
import glob
import os
import re
import sqlite3
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
import config  # noqa: E402

BLUE, ORANGE, GREY, INK = "#257de0", "#f47230", "#c9ced6", "#191919"
st.set_page_config(page_title="Olist Analytics", page_icon="📊", layout="wide")
st.markdown("""<style>
.block-container{padding-top:1.6rem;max-width:1250px}
[data-testid="stMetricValue"]{font-size:1.7rem}
h1,h2,h3{letter-spacing:-0.01em}
</style>""", unsafe_allow_html=True)

if not os.path.exists(config.DB_PATH):
    st.error("Database not found. Run `python run_all.py` first (see README).")
    st.stop()


@st.cache_resource
def connect():
    return sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True, check_same_thread=False)


@st.cache_data
def load_orders():
    df = pd.read_sql_query("SELECT * FROM orders_enriched", connect(),
                           parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"])
    df["month"] = df.order_purchase_timestamp.dt.to_period("M").astype(str)
    return df


def style(fig, h=380):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white", paper_bgcolor="white",
                      font=dict(color=INK), title_font_size=15, legend_title_text="")
    fig.update_xaxes(showgrid=False, linecolor="#e6e8ec")
    fig.update_yaxes(gridcolor="#e6e8ec", zeroline=False)
    return fig


df_all = load_orders()
delivered_all = df_all[df_all.order_status == "delivered"]

# ------------------------------------------------------------------ sidebar filters
st.sidebar.title("Filters")
lo, hi = delivered_all.month.min(), delivered_all.month.max()
months = sorted(m for m in delivered_all.month.unique() if "2017-01" <= m <= "2018-08")
m_from, m_to = st.sidebar.select_slider("Purchase month range", options=months, value=(months[0], months[-1]))
states = sorted(delivered_all.customer_state.unique())
sel_states = st.sidebar.multiselect("Customer state", states, default=[])
st.sidebar.caption("Leave state empty for all of Brazil. Filters apply to the Overview, Delivery and Customers tabs.")

d = delivered_all[(delivered_all.month >= m_from) & (delivered_all.month <= m_to)]
if sel_states:
    d = d[d.customer_state.isin(sel_states)]

st.title("Olist e-commerce analytics")
st.caption("Brazilian marketplace, Sep 2016 - Oct 2018 (Kaggle: olistbr/brazilian-ecommerce). Real orders, anonymised.")

tab_over, tab_deliv, tab_cust, tab_cat, tab_sql, tab_find = st.tabs(
    ["Overview", "Delivery & reviews", "Customers", "Categories & sellers", "SQL workbench", "Findings"])

# ------------------------------------------------------------------ overview
with tab_over:
    per_cust = d.groupby("customer_unique_id").size()
    c = st.columns(6)
    c[0].metric("Revenue (items)", f"R${d.items_value.sum() / 1e6:,.2f}M")
    c[1].metric("Orders", f"{len(d):,}")
    c[2].metric("Avg order value", f"R${d.items_value.mean():,.0f}")
    c[3].metric("Avg review", f"{d.review_score.mean():.2f} / 5")
    c[4].metric("Late deliveries", f"{100 * d.is_late.mean():.1f}%")
    c[5].metric("Repeat customers", f"{100 * (per_cust >= 2).mean():.1f}%")

    m = d.groupby("month").agg(revenue=("items_value", "sum"), orders=("order_id", "count")).reset_index()
    m["mom_growth_%"] = (m.revenue.pct_change() * 100).round(1)
    fig = px.bar(m, x="month", y="revenue", title="Monthly revenue (R$)", color_discrete_sequence=[BLUE],
                 hover_data={"orders": True, "mom_growth_%": True})
    st.plotly_chart(style(fig), width="stretch")
    left, right = st.columns(2)
    pay = d.dropna(subset=["payment_type"]).groupby("payment_type").size().reset_index(name="orders")
    left.plotly_chart(style(px.bar(pay.sort_values("orders"), x="orders", y="payment_type", orientation="h",
                                   title="Orders by payment type", color_discrete_sequence=[BLUE]), 300), width="stretch")
    stt = d.groupby("customer_state").items_value.sum().nlargest(10).reset_index().sort_values("items_value")
    right.plotly_chart(style(px.bar(stt, x="items_value", y="customer_state", orientation="h",
                                    title="Top 10 states by revenue (R$)", color_discrete_sequence=[BLUE]), 300), width="stretch")

# ------------------------------------------------------------------ delivery
with tab_deliv:
    dd = d.dropna(subset=["delay_days", "review_score"]).copy()
    bins = [-1e9, -7, 0, 3, 7, 1e9]
    labels = ["7+ days early", "0-7 days early", "1-3 days late", "4-7 days late", "7+ days late"]
    dd["bucket"] = pd.cut(dd.delay_days, bins=bins, labels=labels)
    b = dd.groupby("bucket", observed=True).agg(orders=("order_id", "count"), avg_review=("review_score", "mean"),
                                                 bad=("review_score", lambda s: 100 * (s <= 2).mean())).reset_index()
    colors = [BLUE, BLUE, ORANGE, ORANGE, ORANGE]
    fig = go.Figure(go.Bar(x=b.bucket.astype(str), y=b.avg_review, marker_color=colors[:len(b)],
                           text=[f"{v:.2f}" for v in b.avg_review], textposition="outside",
                           customdata=b[["orders", "bad"]], hovertemplate="%{x}<br>avg review %{y:.2f}<br>%{customdata[0]:,} orders<br>%{customdata[1]:.0f}% gave 1-2 stars<extra></extra>"))
    fig.update_layout(title="Average review score by delivery vs promised date", yaxis_range=[0, 5.2])
    st.plotly_chart(style(fig), width="stretch")
    s = d.groupby("customer_state").agg(orders=("order_id", "count"), late=("is_late", "mean"), review=("review_score", "mean"),
                                        days=("delivery_days", "mean")).reset_index()
    s["late_%"] = (100 * s.late).round(1)
    fig2 = px.scatter(s, x="late_%", y="review", size="orders", text="customer_state", color_discrete_sequence=[BLUE],
                      title="States: late-delivery rate vs average review (bubble = orders)", hover_data={"days": ":.1f"})
    fig2.update_traces(textposition="top right")
    st.plotly_chart(style(fig2, 420), width="stretch")

# ------------------------------------------------------------------ customers
with tab_cust:
    st.subheader("Repeat purchase and value concentration")
    rep = pd.read_csv(os.path.join(config.PROC_DIR, "sql_04_repeat_purchase.csv"))
    dec = pd.read_csv(os.path.join(config.PROC_DIR, "sql_09_customer_value_deciles.csv"))
    a, b2 = st.columns(2)
    a.plotly_chart(style(px.bar(rep, x="orders_placed", y="pct_of_customers", title="% of customers by number of orders",
                                color_discrete_sequence=[BLUE], text="pct_of_customers"), 330), width="stretch")
    colors = [BLUE if x == 1 else GREY for x in dec.decile]
    figd = go.Figure(go.Bar(x=dec.decile, y=dec.pct_of_revenue, marker_color=colors))
    figd.update_layout(title="% of revenue by customer spend decile (1 = top 10%)")
    b2.plotly_chart(style(figd, 330), width="stretch")

    st.subheader("RFM segments")
    rfm = pd.read_csv(os.path.join(config.PROC_DIR, "rfm_summary.csv"))
    st.dataframe(rfm.rename(columns={"avg_spend": "avg spend (R$)", "avg_recency": "avg days since last order",
                                     "revenue": "revenue (R$)"}), width="stretch", hide_index=True)
    st.caption("97% of customers order once, so Frequency barely varies: segments combine Recency and Monetary quintiles, plus a 'Repeat buyers' group.")

    st.subheader("Cohort retention (% of cohort ordering again)")
    ch = pd.read_csv(os.path.join(config.PROC_DIR, "sql_05_cohort_retention.csv"))
    pv = ch[ch.months_since > 0].pivot(index="cohort_month", columns="months_since", values="retention_pct")
    figh = px.imshow(pv, color_continuous_scale=["#eaf2fc", "#257de0", "#10427c"], aspect="auto", text_auto=".2f",
                     labels=dict(x="Months since first purchase", y="Cohort", color="%"))
    st.plotly_chart(style(figh, 460), width="stretch")

# ------------------------------------------------------------------ categories & sellers
with tab_cat:
    cat = pd.read_csv(os.path.join(config.PROC_DIR, "sql_02_category_ranking_pareto.csv"))
    n80 = int((cat.cumulative_share_pct < 80).sum() + 1)
    st.subheader(f"{n80} of {len(cat)} categories generate 80% of revenue")
    top = cat.head(15).sort_values("revenue")
    st.plotly_chart(style(px.bar(top, x="revenue", y="category", orientation="h", color_discrete_sequence=[BLUE],
                                 title="Top 15 categories by revenue (R$)", hover_data=["orders", "avg_price", "cumulative_share_pct"]), 480),
                    width="stretch")
    st.subheader("Top sellers (30+ orders)")
    sel = pd.read_csv(os.path.join(config.PROC_DIR, "sql_03_seller_performance.csv"))
    st.dataframe(sel, width="stretch", hide_index=True)
    st.subheader("Late-delivery model (time-based test, Apr-Aug 2018)")
    st.image(os.path.join(config.FIG_DIR, "08_late_delivery_model.png"))

# ------------------------------------------------------------------ SQL workbench
with tab_sql:
    st.markdown("Run read-only SQL against the Olist database. Tables: `orders`, `order_items`, `order_payments`, "
                "`order_reviews`, `customers`, `products` (with an English `category`), `sellers`, and the one-row-per-order `orders_enriched`.")
    files = sorted(glob.glob(os.path.join(config.SQL_DIR, "*.sql")))
    names = {os.path.basename(f)[:-4]: f for f in files}
    pick = st.selectbox("Load one of the project's queries", ["(write your own)"] + list(names))
    default = open(names[pick], encoding="utf-8").read() if pick in names else \
        "SELECT customer_state, COUNT(*) AS orders\nFROM orders_enriched\nWHERE order_status = 'delivered'\nGROUP BY 1\nORDER BY 2 DESC\nLIMIT 10;"
    q = st.text_area("SQL", default, height=260, key=f"sql_{pick}")
    if st.button("Run query", type="primary"):
        clean = re.sub(r"--.*", "", q).strip().rstrip(";")
        if not re.match(r"(?is)^(with|select)\b", clean) or ";" in clean:
            st.error("Only a single SELECT / WITH query is allowed.")
        else:
            try:
                res = pd.read_sql_query(clean, connect())
                st.success(f"{len(res):,} rows")
                st.dataframe(res.head(1000), width="stretch", hide_index=True)
                st.download_button("Download CSV", res.to_csv(index=False), "query_result.csv", "text/csv")
            except Exception as exc:
                st.error(f"SQL error: {exc}")

# ------------------------------------------------------------------ findings
with tab_find:
    path = os.path.join(BASE, "INSIGHTS.md")
    st.markdown(open(path, encoding="utf-8").read() if os.path.exists(path) else "INSIGHTS.md not found.")
