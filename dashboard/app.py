"""
Big Data Analytics: Streamlit Executive Dashboard & SQL Workbench
Professional Interactive Visualization of eCommerce Behavior Data & Live Query Engine.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import time
import sqlite3

st.set_page_config(page_title="Big Data Analytics Platform", layout="wide", page_icon="⚡")

# Clean, Professional Light Theme CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #f8fafc;
        color: #0f172a;
    }
    
    .stApp {
        background-color: #f8fafc;
    }
    
    /* Metrics Styling */
    div[data-testid="stMetricValue"] {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0f172a;
    }
    div[data-testid="stMetricLabel"] {
        font-size: 0.80rem;
        font-weight: 600;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    /* Metric Cards */
    div[data-testid="metric-container"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.04);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        border-top: 4px solid #3b82f6;
    }
    
    div[data-testid="metric-container"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.08);
    }

    /* Titles */
    h1, h2, h3 {
        color: #0f172a;
        font-weight: 700 !important;
        letter-spacing: -0.5px;
    }
    
    /* Code Editor Font */
    textarea[data-testid="stTextArea"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.92rem !important;
        line-height: 1.5 !important;
        background-color: #0f172a !important;
        color: #38bdf8 !important;
        border-radius: 8px !important;
    }

    /* Figure Card */
    .fig-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 20px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.03);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .fig-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 16px rgba(0,0,0,0.07);
    }
    
    .badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 8px;
    }
    .badge-blue { background-color: #dbeafe; color: #1e40af; }
    .badge-green { background-color: #dcfce7; color: #166534; }
    .badge-purple { background-color: #f3e8ff; color: #6b21a8; }
    .badge-amber { background-color: #fef3c7; color: #92400e; }
    .badge-rose { background-color: #ffe4e6; color: #9f1239; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# DATA LOADING & CACHING (Memory-Optimized for Instant UI)
# ─────────────────────────────────────────────────────────────

@st.cache_data
def load_data():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(base_dir, "data", "raw", "ecommerce_transactions.csv")
    
    if os.path.exists(csv_path):
        # Stream 100k rows directly from CSV for sub-second load & safe RAM usage
        df = pd.read_csv(csv_path, nrows=100_000)
        return df
    return pd.DataFrame()

@st.cache_resource
def get_sql_database():
    """Initializes high-performance in-memory SQLite database from processed CSV."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(base_dir, "data", "raw", "ecommerce_transactions.csv")
    
    if os.path.exists(csv_path):
        df_sql = pd.read_csv(csv_path, nrows=100_000)
    else:
        return None, 0, []
        
    # Deduplicate column names case-insensitively for SQLite compatibility
    cols_to_keep = []
    seen = set()
    for c in df_sql.columns:
        if c.lower() not in seen:
            seen.add(c.lower())
            cols_to_keep.append(c)
    df_sql = df_sql[cols_to_keep]
    
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("PRAGMA temp_store = MEMORY;")
    df_sql.to_sql("transactions", conn, index=False, if_exists="replace")
    return conn, len(df_sql), df_sql.columns.tolist()

# ─────────────────────────────────────────────────────────────
# EDA FIGURES METADATA
# ─────────────────────────────────────────────────────────────

CORE_FIGURES_CATALOG = [
    {
        "file": "1_revenue_by_category.png",
        "title": "Figure 1: Revenue & Units Sold by Product Category",
        "category": "Batch Analytics",
        "tag": "badge-blue",
        "desc": "Aggregated gross sales volume ($ Millions) and total units moved across retail product categories."
    },
    {
        "file": "2_monthly_sales_trend.png",
        "title": "Figure 2: Time-Series Monthly Revenue Velocity Trend",
        "category": "Time-Series",
        "tag": "badge-amber",
        "desc": "Chronological revenue velocity trajectory showing monthly sales trends and order dynamics."
    },
    {
        "file": "3_regional_distribution.png",
        "title": "Figure 3: Global Regional Sales & Order Distribution",
        "category": "Geographic OLAP",
        "tag": "badge-green",
        "desc": "Continental market penetration, average order basket values, and geographic revenue contribution."
    },
    {
        "file": "4_payment_fraud_analysis.png",
        "title": "Figure 4: Payment Gateway Security & Fraud Loss Exposure",
        "category": "Risk & Fraud",
        "tag": "badge-rose",
        "desc": "Financial risk analysis comparing fraud frequency and dollar loss across credit card, UPI, debit, and COD."
    },
    {
        "file": "5_rfm_customer_clusters.png",
        "title": "Figure 5: Unsupervised K-Means RFM Customer Segments",
        "category": "Machine Learning",
        "tag": "badge-purple",
        "desc": "4-Tier customer behavior clustering: Champions (VIP), Loyalists, Potential Growth, and At-Risk Hibernating."
    },
    {
        "file": "6_order_priority_delivery_status.png",
        "title": "Figure 6: Delivery Fulfillment Status by Order Priority",
        "category": "Logistics Analytics",
        "tag": "badge-amber",
        "desc": "Fulfillment success, processing latency, and return rates across Standard, Next-Day, and Express delivery."
    },
    {
        "file": "7_correlation_heatmap.png",
        "title": "Figure 7: Multi-Dimensional Correlation Matrix Heatmap",
        "category": "Statistical EDA",
        "tag": "badge-blue",
        "desc": "Pearson correlation matrix across unit price, discount percent, ratings, session time, and fraud flags."
    },
    {
        "file": "8_device_channel_share.png",
        "title": "Figure 8: Device Channel Market Share & User Engagement",
        "category": "Channel Analytics",
        "tag": "badge-green",
        "desc": "Shopping activity distribution across Mobile App (Android/iOS), Desktop Web, Mobile Web, and Tablets."
    }
]

# ─────────────────────────────────────────────────────────────
# PRESET QUERY CATALOG
# ─────────────────────────────────────────────────────────────

PRESET_QUERIES = {
    "⚡ Write Custom SQL Query": {
        "desc": "Write any custom SQL SELECT statement directly against the `transactions` table.",
        "sql": """SELECT 
    Product_Category,
    COUNT(*) AS Total_Orders,
    ROUND(SUM(Total_Amount), 2) AS Revenue_USD,
    ROUND(AVG(Total_Amount), 2) AS Avg_Order_USD
FROM transactions
WHERE event_type = 'purchase'
GROUP BY Product_Category
ORDER BY Revenue_USD DESC
LIMIT 10;"""
    },
    "1. Top 10 Product Categories by Revenue": {
        "desc": "Aggregates revenue, unit volume, and order counts per product category.",
        "sql": """SELECT 
    Product_Category,
    COUNT(*) AS Total_Purchases,
    SUM(Quantity) AS Total_Units_Sold,
    ROUND(SUM(Total_Amount), 2) AS Total_Revenue_USD,
    ROUND(AVG(Total_Amount), 2) AS Avg_Order_Value_USD
FROM transactions
WHERE event_type = 'purchase'
GROUP BY Product_Category
ORDER BY Total_Revenue_USD DESC
LIMIT 10;"""
    },
    "2. Regional Market Share & Delivery Performance": {
        "desc": "Measures total orders, revenue contribution, and delivery success vs return rates by continent.",
        "sql": """SELECT 
    Customer_Region,
    COUNT(DISTINCT Customer_ID) AS Unique_Customers,
    COUNT(*) AS Total_Orders,
    ROUND(SUM(Total_Amount), 2) AS Total_Revenue_USD,
    ROUND(SUM(CASE WHEN Delivery_Status = 'Delivered' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS Delivered_Pct,
    ROUND(SUM(CASE WHEN Delivery_Status = 'Returned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS Return_Rate_Pct
FROM transactions
WHERE event_type = 'purchase'
GROUP BY Customer_Region
ORDER BY Total_Revenue_USD DESC;"""
    },
    "3. Payment Gateway Fraud Exposure & Risk": {
        "desc": "Calculates fraud incident counts, fraud rates, and financial loss exposure across payment methods.",
        "sql": """SELECT 
    Payment_Method,
    COUNT(*) AS Total_Transactions,
    SUM(Is_Fraudulent) AS Fraudulent_Txns,
    ROUND(AVG(Is_Fraudulent) * 100, 2) AS Fraud_Rate_Pct,
    ROUND(SUM(Total_Amount), 2) AS Total_Volume_USD,
    ROUND(SUM(CASE WHEN Is_Fraudulent = 1 THEN Total_Amount ELSE 0 END), 2) AS Fraud_Exposure_USD
FROM transactions
WHERE event_type = 'purchase'
GROUP BY Payment_Method
ORDER BY Fraud_Exposure_USD DESC;"""
    },
    "4. Top 10 High-Value VIP Customers (Lifetime Spend)": {
        "desc": "Identifies the highest grossing customers with their location, age, order count, and ratings.",
        "sql": """SELECT 
    Customer_ID,
    Customer_Region,
    Country,
    Customer_Age,
    Customer_Gender,
    COUNT(*) AS Orders_Placed,
    ROUND(SUM(Total_Amount), 2) AS Lifetime_Value_USD,
    ROUND(AVG(Customer_Rating), 2) AS Avg_Satisfaction_Rating
FROM transactions
WHERE event_type = 'purchase'
GROUP BY Customer_ID, Customer_Region, Country, Customer_Age, Customer_Gender
ORDER BY Lifetime_Value_USD DESC
LIMIT 10;"""
    },
    "5. Device Channels vs Delivery Priority Matrix": {
        "desc": "Compares mobile apps vs desktop browsers on order volume and express delivery adoption.",
        "sql": """SELECT 
    Device_Channel,
    COUNT(*) AS Total_Orders,
    ROUND(SUM(Total_Amount), 2) AS Total_Revenue_USD,
    ROUND(AVG(Session_Duration_Min), 1) AS Avg_Session_Min,
    ROUND(SUM(CASE WHEN Order_Priority = 'Express Same-Day' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS Express_Priority_Pct
FROM transactions
GROUP BY Device_Channel
ORDER BY Total_Revenue_USD DESC;"""
    },
    "6. Customer Age Demographics & Basket Size": {
        "desc": "Segments customers into generational age brackets and analyzes total revenue and ticket size.",
        "sql": """SELECT 
    CASE 
        WHEN Customer_Age < 25 THEN '18-24 (Gen-Z)'
        WHEN Customer_Age BETWEEN 25 AND 40 THEN '25-40 (Millennials)'
        WHEN Customer_Age BETWEEN 41 AND 55 THEN '41-55 (Gen-X)'
        ELSE '55+ (Boomers)'
    END AS Age_Bracket,
    COUNT(*) AS Total_Purchases,
    ROUND(SUM(Total_Amount), 2) AS Revenue_USD,
    ROUND(AVG(Total_Amount), 2) AS Avg_Order_Value_USD
FROM transactions
WHERE event_type = 'purchase'
GROUP BY 1
ORDER BY Revenue_USD DESC;"""
    },
    "7. Brand Conversion Funnel (Views vs Carts vs Buys)": {
        "desc": "Analyzes which product brands convert window shoppers into actual purchasers.",
        "sql": """SELECT 
    Sub_Category AS Brand_Name,
    COUNT(*) AS Total_Interactions,
    SUM(CASE WHEN event_type = 'view' THEN 1 ELSE 0 END) AS Views,
    SUM(CASE WHEN event_type = 'cart' THEN 1 ELSE 0 END) AS Carts,
    SUM(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END) AS Purchases,
    ROUND(SUM(CASE WHEN event_type = 'purchase' THEN 1.0 ELSE 0 END) * 100.0 / COUNT(*), 2) AS Purchase_Conversion_Pct
FROM transactions
WHERE Sub_Category != 'unbranded'
GROUP BY Sub_Category
HAVING Purchases >= 5
ORDER BY Purchases DESC
LIMIT 10;"""
    }
}

# ─────────────────────────────────────────────────────────────
# HEADER & DATASET TELEMETRY
# ─────────────────────────────────────────────────────────────

st.title("⚡ Big Data Analytics Platform")
st.markdown("<p style='font-size: 1.05rem; color: #64748b; margin-top: -10px; margin-bottom: 1.5rem;'>Enterprise E-Commerce Telemetry, Distributed SQL Workbench & Analytical Cockpit</p>", unsafe_allow_html=True)

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
oct_csv_path = os.path.join(base_dir, "dataset", "2019-Oct.csv")
raw_csv_path = os.path.join(base_dir, "data", "raw", "ecommerce_transactions.csv")
parquet_path = os.path.join(base_dir, "data", "processed", "cleaned_transactions.parquet")

# Dataset sizes are measured from the files on disk (never hard-coded)
def _fmt_size(path):
    if not os.path.exists(path):
        return "n/a"
    n = os.path.getsize(path)
    return f"{n / 1024**3:.2f} GB" if n >= 1024**3 else f"{n / 1024**2:.1f} MB"

raw_csv_size = _fmt_size(raw_csv_path)
parquet_size = _fmt_size(parquet_path)
if os.path.exists(raw_csv_path) and os.path.exists(parquet_path):
    storage_saved = f"{(1 - os.path.getsize(parquet_path) / os.path.getsize(raw_csv_path)) * 100:.1f}% Saved"
else:
    storage_saved = "n/a"

df = load_data()

if df.empty:
    st.error("⚠️ Dataset not found. Please run the ingestion pipeline first: `python run_all.py`")
    st.stop()

# ─────────────────────────────────────────────────────────────
# MAIN NAVIGATION TABS
# ─────────────────────────────────────────────────────────────

tab_cockpit, tab_figures, tab_workbench, tab_reference = st.tabs([
    "📊 Executive Cockpit", 
    "🖼️ Visual Analytics (EDA Figures)",
    "🔍 Interactive SQL Workbench", 
    "📖 Query Reference & Cheat Sheet"
])

# ─────────────────────────────────────────────────────────────
# TAB 1: EXECUTIVE COCKPIT
# ─────────────────────────────────────────────────────────────

with tab_cockpit:
    st.sidebar.markdown("### 🎛️ Cockpit Filters")
    st.sidebar.caption("Applies to the Executive Cockpit tab")
    
    # Date handling
    if 'Order_Date' in df.columns:
        df['Order_Date'] = pd.to_datetime(df['Order_Date'])
    
    selected_region = st.sidebar.multiselect(
        "Region", 
        options=sorted(df['Customer_Region'].dropna().unique()), 
        default=sorted(df['Customer_Region'].dropna().unique())
    )
    selected_payment = st.sidebar.multiselect(
        "Payment Method", 
        options=sorted(df['Payment_Method'].dropna().unique()), 
        default=sorted(df['Payment_Method'].dropna().unique())
    )
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🗄️ Dataset Telemetry")
    st.sidebar.metric("Pipeline Raw CSV", raw_csv_size, f"{len(df):,} loaded rows")
    st.sidebar.metric("Columnar Parquet", parquet_size, storage_saved)
    
    # Filter Data
    filtered_df = df[
        (df['Customer_Region'].isin(selected_region)) & 
        (df['Payment_Method'].isin(selected_payment))
    ]
    
    purchases = filtered_df[filtered_df['event_type'] == 'purchase']
    total_revenue = purchases['Total_Amount'].sum() if not purchases.empty else 0
    total_events = len(filtered_df)
    total_users = filtered_df['Customer_ID'].nunique() if 'Customer_ID' in filtered_df.columns else 0
    fraud_txns = purchases['Is_Fraudulent'].sum() if ('Is_Fraudulent' in purchases.columns and not purchases.empty) else 0
    fraud_rate = min((fraud_txns / len(purchases)) * 100, 100.0) if len(purchases) > 0 else 0

    st.markdown("### 🗄️ Big Data Architecture & Ingestion Telemetry")
    b_col1, b_col2, b_col3 = st.columns(3)
    with b_col1:
        st.metric("Raw CSV", raw_csv_size, f"{len(df):,} rows loaded (31 columns)")
    with b_col2:
        st.metric("Optimized Parquet", parquet_size, "Snappy-compressed columnar")
    with b_col3:
        st.metric("Storage Reduction", storage_saved, "Parquet vs CSV on disk")

    st.markdown("<hr style='margin: 15px 0;'>", unsafe_allow_html=True)

    st.markdown("### 📈 Live Business Performance Cockpit")
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Total Revenue", f"${total_revenue:,.0f}")
    with col2:
        st.metric("Events Analyzed", f"{total_events:,}")
    with col3:
        st.metric("Unique Customers", f"{total_users:,}")
    with col4:
        conv_rate = (len(purchases) / total_events * 100) if total_events else 0
        st.metric("Conversion Rate", f"{conv_rate:.2f}%")
    with col5:
        st.metric("Fraud Rate Detected", f"{fraud_rate:.2f}%")

    st.markdown("---")

    chart_layout = dict(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter", color="#334155"),
        margin=dict(l=20, r=20, t=40, b=20),
        xaxis=dict(showgrid=False, zeroline=False),
        yaxis=dict(showgrid=True, gridcolor='#f1f5f9', zeroline=False)
    )

    # Row 1
    colA, colB = st.columns([1.5, 1])

    with colA:
        st.markdown("### 📈 Revenue Velocity (Hourly Time-Series)")
        if not purchases.empty and 'Order_Date' in purchases.columns:
            time_series = purchases.set_index('Order_Date').resample('h')['Total_Amount'].sum().reset_index()
            fig_ts = px.line(time_series, x='Order_Date', y='Total_Amount', color_discrete_sequence=["#3b82f6"])
            fig_ts.update_layout(**chart_layout)
            fig_ts.update_xaxes(title="Time")
            fig_ts.update_yaxes(title="Revenue ($)")
            st.plotly_chart(fig_ts, use_container_width=True)
        else:
            st.info("No purchase events available for current filter selection.")

    with colB:
        st.markdown("### 🧠 ML RFM Customer Segments")
        rfm_path = os.path.join(base_dir, "data", "processed", "rfm_segmented_customers.csv")
        if os.path.exists(rfm_path):
            rfm_df = pd.read_csv(rfm_path)
            segment_counts = rfm_df['Customer_Segment'].value_counts().reset_index()
            segment_counts.columns = ['Segment', 'Count']
            fig_pie = px.pie(segment_counts, names='Segment', values='Count', hole=0.6,
                             color_discrete_sequence=["#3b82f6", "#10b981", "#f59e0b", "#ef4444"])
            fig_pie.update_layout(**chart_layout, showlegend=True, 
                                  legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5))
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.warning("ML Segmentation data not found. Run Stage 5 in run_all.py.")

    st.markdown("---")
    
    # Row 2
    colC, colD = st.columns(2)
    with colC:
        st.markdown("### 🌍 Regional Revenue Contribution")
        if not purchases.empty:
            region_sales = purchases.groupby("Customer_Region")['Total_Amount'].sum().reset_index()
            fig_region = px.bar(region_sales, x='Customer_Region', y='Total_Amount', color='Total_Amount', color_continuous_scale='Blues')
            fig_region.update_layout(**chart_layout, coloraxis_showscale=False)
            fig_region.update_xaxes(title="")
            fig_region.update_yaxes(title="Revenue ($)")
            st.plotly_chart(fig_region, use_container_width=True)
        
    with colD:
        st.markdown("### 🛡️ Payment Method vs Fraud Exposure")
        if not purchases.empty and 'Is_Fraudulent' in purchases.columns:
            fraud_analysis = purchases.groupby('Payment_Method').agg(
                Total_Amount=('Total_Amount', 'sum'),
                Fraud_Txns=('Is_Fraudulent', 'sum')
            ).reset_index()
            fig_fraud = px.scatter(fraud_analysis, x='Total_Amount', y='Fraud_Txns', size='Total_Amount', color='Payment_Method', hover_name='Payment_Method')
            fig_fraud.update_layout(**chart_layout)
            fig_fraud.update_xaxes(title="Total Volume ($)")
            fig_fraud.update_yaxes(title="Fraud Incidents")
            st.plotly_chart(fig_fraud, use_container_width=True)

# ─────────────────────────────────────────────────────────────
# TAB 2: VISUAL ANALYTICS (eda/figures)
# ─────────────────────────────────────────────────────────────

with tab_figures:
    st.markdown("### 🖼️ Big Data Visual Analytics Gallery")
    st.markdown("High-resolution analytical figures generated by the pipeline.")
    
    target_dir = os.path.join(base_dir, "eda", "figures")
    active_catalog = CORE_FIGURES_CATALOG

    if not os.path.exists(target_dir):
        st.warning(f"⚠️ Target directory `{target_dir}` not found. Run Stage 6 in `run_all.py`.")
    else:
        st.caption(f"Displaying figures from: `{target_dir}`")
        st.markdown("<hr style='margin: 10px 0 20px 0;'>", unsafe_allow_html=True)

        col_left, col_right = st.columns(2)
        
        for idx, fig_meta in enumerate(active_catalog):
            target_col = col_left if (idx % 2 == 0) else col_right
            fig_file_path = os.path.join(target_dir, fig_meta["file"])
            
            with target_col:
                st.markdown(f"""
                <div class="fig-card">
                    <span class="badge {fig_meta.get('tag', 'badge-blue')}">{fig_meta.get('category', 'Analytics')}</span>
                    <h4 style="margin: 4px 0 8px 0; font-size: 1.05rem;">{fig_meta['title']}</h4>
                    <p style="font-size: 0.85rem; color: #64748b; margin-bottom: 12px;">{fig_meta['desc']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                if os.path.exists(fig_file_path):
                    st.image(fig_file_path, use_container_width=True)
                else:
                    st.info(f"Figure file `{fig_meta['file']}` not found.")
                
                st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# TAB 3: INTERACTIVE SQL WORKBENCH
# ─────────────────────────────────────────────────────────────

with tab_workbench:
    st.markdown("### 🔍 Live Big Data SQL Workbench")
    st.markdown(
        "Execute manual SQL queries directly against the in-memory transactional database. "
        "Query the table named **`transactions`**."
    )
    
    conn, table_rows, available_cols = get_sql_database()
    
    if conn is None:
        st.error("⚠️ SQL database could not be initialized. Please verify that `data/raw/ecommerce_transactions.csv` exists.")
    else:
        # Header Info Bar
        info_col1, info_col2, info_col3 = st.columns([1.5, 1.5, 3])
        with info_col1:
            st.markdown(f"**Target Table:** `transactions`")
        with info_col2:
            st.markdown(f"**Active In-Memory Rows:** `{table_rows:,}`")
        with info_col3:
            st.markdown(f"**Total Attributes:** `{len(available_cols)} columns`")
        
        st.markdown("<hr style='margin: 10px 0 20px 0;'>", unsafe_allow_html=True)
        
        # Template selector
        selected_template_key = st.selectbox(
            "📋 Select a Query Template (or choose 'Custom SQL'):",
            options=list(PRESET_QUERIES.keys()),
            index=0
        )
        
        template_info = PRESET_QUERIES[selected_template_key]
        st.caption(f"ℹ️ **Description:** {template_info['desc']}")

        # In-place Reference Cheat Sheet Expander
        with st.expander("💡 Quick Reference: What to Give as Input for What Query", expanded=False):
            st.markdown("""
| Business Question / Goal | Inputs Needed (`SELECT` / `GROUP BY`) | Filter (`WHERE`) | Expected Logic / Aggregation |
|---|---|---|---|
| **Revenue by Category** | `Product_Category`, `Total_Amount`, `Quantity` | `event_type = 'purchase'` | `SUM(Total_Amount) AS Revenue, COUNT(*)` |
| **Regional Sales & Returns** | `Customer_Region`, `Total_Amount`, `Delivery_Status` | `event_type = 'purchase'` | `SUM(Total_Amount), SUM(Delivery_Status='Returned')` |
| **Fraud Risk by Gateway** | `Payment_Method`, `Is_Fraudulent`, `Total_Amount` | `event_type = 'purchase'` | `SUM(Is_Fraudulent), SUM(CASE WHEN Is_Fraudulent=1 THEN Total_Amount ELSE 0 END)` |
| **Top VIP Spender Customers**| `Customer_ID`, `Country`, `Customer_Age`, `Total_Amount` | `event_type = 'purchase'` | `SUM(Total_Amount) DESC LIMIT 10` |
| **Age Group Demographics** | `Customer_Age`, `Total_Amount` | `event_type = 'purchase'` | `CASE WHEN Customer_Age < 25 ... GROUP BY Age_Bracket` |
| **Mobile vs Desktop** | `Device_Channel`, `Session_Duration_Min`, `Total_Amount` | None | `COUNT(*), AVG(Session_Duration_Min), SUM(Total_Amount)` |
| **Brand Conversion Funnel** | `Sub_Category` (Brand), `event_type` | `Sub_Category != 'unbranded'`| `SUM(event_type='view'), SUM(event_type='purchase')` |
| **Order Priority & Delivery**| `Order_Priority`, `Delivery_Status`, `Shipping_Cost`| `event_type = 'purchase'` | `COUNT(*), AVG(Shipping_Cost)` |
            """)
            st.caption("👉 For detailed query examples and full table schema, switch to the '📖 Query Reference & Cheat Sheet' tab above.")
        
        # SQL Editor Text Area
        default_query_text = template_info["sql"]
        user_query = st.text_area(
            "SQL Query Editor (Edit or enter your custom query below):",
            value=default_query_text,
            height=190,
            key="sql_editor_area"
        )
        
        # Action Bar
        btn_col1, btn_col2, btn_col3 = st.columns([1.2, 1.5, 4])
        with btn_col1:
            execute_clicked = st.button("▶️ Run Query", type="primary", use_container_width=True)
        with btn_col2:
            auto_chart = st.checkbox("📊 Auto-Generate Chart", value=True)
            
        # Execute Query
        if execute_clicked or "last_executed_sql" not in st.session_state or st.session_state.get("run_on_switch") != selected_template_key:
            st.session_state["run_on_switch"] = selected_template_key
            st.session_state["last_executed_sql"] = user_query
            
            try:
                t_start = time.time()
                res_df = pd.read_sql_query(user_query, conn)
                t_elapsed = time.time() - t_start
                
                st.session_state["query_result_df"] = res_df
                st.session_state["query_elapsed_time"] = t_elapsed
                st.session_state["query_error"] = None
            except Exception as e:
                st.session_state["query_result_df"] = None
                st.session_state["query_error"] = str(e)

        # Display Results
        if st.session_state.get("query_error"):
            st.error(f"❌ SQL Execution Error:\n`{st.session_state['query_error']}`")
            st.info("💡 Tip: Check your column names against the 'Query Reference & Cheat Sheet' tab.")
        elif st.session_state.get("query_result_df") is not None:
            res_df = st.session_state["query_result_df"]
            t_elapsed = st.session_state.get("query_elapsed_time", 0.0)
            
            # Execution Metrics
            st.success(f"⚡ Query executed successfully in **{t_elapsed:.4f} seconds** — Returned **{len(res_df):,}** rows and **{len(res_df.columns)}** columns.")
            
            # Action button for download
            csv_data = res_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Results as CSV",
                data=csv_data,
                file_name="query_results.csv",
                mime="text/csv"
            )
            
            # Interactive Table
            st.dataframe(res_df, use_container_width=True)
            
            # Auto Chart Rendering
            if auto_chart and len(res_df) > 0 and len(res_df.columns) >= 2:
                numeric_cols = res_df.select_dtypes(include=['float64', 'int64', 'float32', 'int32']).columns.tolist()
                cat_cols = [c for c in res_df.columns if c not in numeric_cols]
                
                if cat_cols and numeric_cols:
                    st.markdown("#### 📊 Visual Summary")
                    x_col = cat_cols[0]
                    y_col = numeric_cols[0]
                    
                    chart_col1, chart_col2 = st.columns([3, 1])
                    with chart_col2:
                        chart_type = st.selectbox("Chart Type:", ["Bar Chart", "Line Chart", "Scatter Plot"])
                        selected_y = st.selectbox("Metric (Y-Axis):", numeric_cols, index=0)
                    
                    with chart_col1:
                        if chart_type == "Bar Chart":
                            fig = px.bar(res_df.head(25), x=x_col, y=selected_y, color=selected_y, color_continuous_scale="Blues")
                        elif chart_type == "Line Chart":
                            fig = px.line(res_df.head(50), x=x_col, y=selected_y, markers=True, color_discrete_sequence=["#3b82f6"])
                        else:
                            fig = px.scatter(res_df, x=x_col, y=selected_y, size=selected_y if (res_df[selected_y] > 0).all() else None, color_discrete_sequence=["#3b82f6"])
                        
                        fig.update_layout(
                            paper_bgcolor='rgba(0,0,0,0)',
                            plot_bgcolor='rgba(0,0,0,0)',
                            margin=dict(l=20, r=20, t=30, b=20),
                            xaxis=dict(showgrid=False),
                            yaxis=dict(showgrid=True, gridcolor='#f1f5f9')
                        )
                        st.plotly_chart(fig, use_container_width=True)

# ─────────────────────────────────────────────────────────────
# TAB 4: QUERY REFERENCE & CHEAT SHEET
# ─────────────────────────────────────────────────────────────

with tab_reference:
    st.markdown("### 📖 Big Data Query Reference & Cheat Sheet")
    st.markdown("This guide details **what input columns and conditions to give** for specific business and analytical queries.")

    st.markdown("---")
    st.markdown("### 🎯 'What to Ask' ➔ 'What to Give as Input' Reference List")
    
    st.markdown("""
    Use this lookup table to formulate custom manual SQL queries. All queries run on the table `transactions`.
    """)
    
    ref_data = [
        {
            "Business Question / Goal": "💰 Revenue by Product Category",
            "Columns Needed (SELECT / GROUP BY)": "Product_Category, Total_Amount, Quantity",
            "Filter Condition (WHERE)": "event_type = 'purchase'",
            "Aggregations & Logic": "SUM(Total_Amount) AS Revenue, COUNT(*) AS Orders, SUM(Quantity) AS Units",
            "Sample Query": "SELECT Product_Category, COUNT(*), SUM(Total_Amount) FROM transactions WHERE event_type='purchase' GROUP BY 1 ORDER BY 3 DESC LIMIT 10;"
        },
        {
            "Business Question / Goal": "🌍 Regional Sales & Return Rate",
            "Columns Needed (SELECT / GROUP BY)": "Customer_Region, Total_Amount, Delivery_Status",
            "Filter Condition (WHERE)": "event_type = 'purchase'",
            "Aggregations & Logic": "SUM(Total_Amount), SUM(CASE WHEN Delivery_Status='Returned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*)",
            "Sample Query": "SELECT Customer_Region, SUM(Total_Amount), ROUND(AVG(Delivery_Status='Returned')*100, 2) AS Return_Pct FROM transactions WHERE event_type='purchase' GROUP BY 1;"
        },
        {
            "Business Question / Goal": "🛡️ Fraud Exposure by Payment Method",
            "Columns Needed (SELECT / GROUP BY)": "Payment_Method, Is_Fraudulent, Total_Amount",
            "Filter Condition (WHERE)": "event_type = 'purchase'",
            "Aggregations & Logic": "SUM(Is_Fraudulent) AS Fraud_Count, SUM(CASE WHEN Is_Fraudulent=1 THEN Total_Amount ELSE 0 END) AS Loss",
            "Sample Query": "SELECT Payment_Method, COUNT(*), SUM(Is_Fraudulent), SUM(CASE WHEN Is_Fraudulent=1 THEN Total_Amount ELSE 0 END) AS Fraud_Loss FROM transactions WHERE event_type='purchase' GROUP BY 1 ORDER BY Fraud_Loss DESC;"
        },
        {
            "Business Question / Goal": "💎 Top VIP Spender Customers",
            "Columns Needed (SELECT / GROUP BY)": "Customer_ID, Total_Amount, Customer_Region, Country",
            "Filter Condition (WHERE)": "event_type = 'purchase'",
            "Aggregations & Logic": "SUM(Total_Amount) AS Lifetime_Value, COUNT(*) AS Total_Orders, AVG(Customer_Rating)",
            "Sample Query": "SELECT Customer_ID, Country, COUNT(*) AS Orders, ROUND(SUM(Total_Amount), 2) AS Lifetime_USD FROM transactions WHERE event_type='purchase' GROUP BY 1, 2 ORDER BY Lifetime_USD DESC LIMIT 10;"
        },
        {
            "Business Question / Goal": "📱 Mobile vs Desktop Engagement",
            "Columns Needed (SELECT / GROUP BY)": "Device_Channel, Session_Duration_Min, Total_Amount",
            "Filter Condition (WHERE)": "None (or event_type='purchase')",
            "Aggregations & Logic": "COUNT(*) AS Events, AVG(Session_Duration_Min) AS Avg_Duration, SUM(Total_Amount)",
            "Sample Query": "SELECT Device_Channel, COUNT(*), ROUND(AVG(Session_Duration_Min), 1), ROUND(SUM(Total_Amount), 2) FROM transactions GROUP BY 1 ORDER BY 4 DESC;"
        },
        {
            "Business Question / Goal": "👥 Age Group Spending Demographics",
            "Columns Needed (SELECT / GROUP BY)": "Customer_Age, Total_Amount",
            "Filter Condition (WHERE)": "event_type = 'purchase'",
            "Aggregations & Logic": "CASE WHEN Customer_Age < 25 THEN '18-24' ... END AS Age_Bracket, SUM(Total_Amount)",
            "Sample Query": "SELECT CASE WHEN Customer_Age < 30 THEN '<30' ELSE '30+' END AS Age_Group, COUNT(*), SUM(Total_Amount) FROM transactions WHERE event_type='purchase' GROUP BY 1;"
        },
        {
            "Business Question / Goal": "🚚 Fast Shipping vs Standard Delivery",
            "Columns Needed (SELECT / GROUP BY)": "Order_Priority, Delivery_Status, Shipping_Cost",
            "Filter Condition (WHERE)": "event_type = 'purchase'",
            "Aggregations & Logic": "COUNT(*), AVG(Shipping_Cost), SUM(CASE WHEN Delivery_Status='Delivered' THEN 1 ELSE 0 END)",
            "Sample Query": "SELECT Order_Priority, Delivery_Status, COUNT(*), ROUND(AVG(Shipping_Cost), 2) FROM transactions WHERE event_type='purchase' GROUP BY 1, 2;"
        },
        {
            "Business Question / Goal": "🏷️ Brand Conversion (View -> Cart -> Buy)",
            "Columns Needed (SELECT / GROUP BY)": "Sub_Category (Brand), event_type",
            "Filter Condition (WHERE)": "Sub_Category != 'unbranded'",
            "Aggregations & Logic": "SUM(CASE WHEN event_type='view' THEN 1 ELSE 0 END), SUM(CASE WHEN event_type='purchase' THEN 1 ELSE 0 END)",
            "Sample Query": "SELECT Sub_Category AS Brand, COUNT(*) AS Total, SUM(event_type='purchase') AS Purchases FROM transactions WHERE Sub_Category!='unbranded' GROUP BY 1 HAVING Purchases > 5 ORDER BY Purchases DESC LIMIT 10;"
        }
    ]
    
    st.table(pd.DataFrame(ref_data))

    st.markdown("---")
    st.markdown("### 🗃️ Complete Schema Definition (`transactions` Table)")
    st.markdown("Below are all available attributes you can reference in your `SELECT`, `WHERE`, `GROUP BY`, and `ORDER BY` clauses:")
    
    schema_data = [
        {"Column Name": "Transaction_ID", "Type": "STRING", "Category": "Identifier", "Description": "Unique transaction session UUID"},
        {"Column Name": "Customer_ID", "Type": "STRING", "Category": "Customer", "Description": "Customer identifier (e.g., CUST_541312140)"},
        {"Column Name": "Customer_Age", "Type": "INTEGER", "Category": "Customer", "Description": "Customer age in years (18 to 65)"},
        {"Column Name": "Customer_Gender", "Type": "STRING", "Category": "Customer", "Description": "Male or Female"},
        {"Column Name": "Customer_Region", "Type": "STRING", "Category": "Location", "Description": "North America, Europe, Asia-Pacific, Latin America, Middle East & Africa"},
        {"Column Name": "Country", "Type": "STRING", "Category": "Location", "Description": "USA, Canada, UK, Germany, France, Japan, Australia, India, Brazil"},
        {"Column Name": "Product_Category", "Type": "STRING", "Category": "Product", "Description": "Product department (e.g. appliances, computers, apparel, electronics)"},
        {"Column Name": "Sub_Category", "Type": "STRING", "Category": "Product", "Description": "Brand name (e.g. apple, samsung, lenovo, shiseido)"},
        {"Column Name": "Unit_Price", "Type": "FLOAT", "Category": "Financial", "Description": "Catalog item price in USD"},
        {"Column Name": "Quantity", "Type": "INTEGER", "Category": "Financial", "Description": "Number of units purchased in transaction"},
        {"Column Name": "Discount_Percent", "Type": "FLOAT", "Category": "Financial", "Description": "Applied discount percentage (0.0 to 0.20)"},
        {"Column Name": "Shipping_Cost", "Type": "FLOAT", "Category": "Financial", "Description": "Shipping fee charged in USD ($5.00 to $25.00)"},
        {"Column Name": "Total_Amount", "Type": "FLOAT", "Category": "Financial", "Description": "Final order amount in USD"},
        {"Column Name": "Net_Profit_Estimate", "Type": "FLOAT", "Category": "Financial", "Description": "Estimated net operating profit for transaction"},
        {"Column Name": "Payment_Method", "Type": "STRING", "Category": "Channel", "Description": "Credit Card, PayPal, Debit Card, UPI / Digital Wallet, Cash on Delivery"},
        {"Column Name": "Device_Channel", "Type": "STRING", "Category": "Channel", "Description": "Mobile App (Android), Mobile App (iOS), Web Desktop, Mobile Web, Tablet"},
        {"Column Name": "Order_Priority", "Type": "STRING", "Category": "Logistics", "Description": "Standard, Express Same-Day, Next-Day"},
        {"Column Name": "Delivery_Status", "Type": "STRING", "Category": "Logistics", "Description": "Delivered, Shipped, Processing, Returned"},
        {"Column Name": "Customer_Rating", "Type": "FLOAT", "Category": "Behavior", "Description": "Customer feedback rating (1.0 to 5.0 stars)"},
        {"Column Name": "Session_Duration_Min", "Type": "FLOAT", "Category": "Behavior", "Description": "Length of customer shopping session in minutes"},
        {"Column Name": "Is_Fraudulent", "Type": "INTEGER", "Category": "Security", "Description": "0 for genuine transactions, 1 for flagged fraudulent order"},
        {"Column Name": "event_type", "Type": "STRING", "Category": "Clickstream", "Description": "view, cart, or purchase"},
        {"Column Name": "Order_Date", "Type": "DATETIME", "Category": "Temporal", "Description": "Timestamp of order (YYYY-MM-DD HH:MM:SS)"},
        {"Column Name": "Order_Year", "Type": "INTEGER", "Category": "Temporal", "Description": "Extracted calendar year (e.g., 2019, 2024)"},
        {"Column Name": "Order_Month", "Type": "INTEGER", "Category": "Temporal", "Description": "Extracted calendar month (1 to 12)"},
        {"Column Name": "Order_Hour", "Type": "INTEGER", "Category": "Temporal", "Description": "Hour of day (0 to 23)"},
        {"Column Name": "Is_Weekend", "Type": "INTEGER", "Category": "Temporal", "Description": "1 if Saturday/Sunday, 0 if weekday"}
    ]
    
    st.dataframe(pd.DataFrame(schema_data), use_container_width=True, hide_index=True)

st.markdown("<div style='text-align: center; color: #94a3b8; font-size: 0.85rem; margin-top: 40px;'>Big Data Analytics Platform • Distributed Query Engine & Telemetry</div>", unsafe_allow_html=True)
