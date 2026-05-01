import streamlit as st
import pandas as pd
import psycopg2
import plotly.express as px
import plotly.graph_objects as go

from utils import (
    latest_snapshot,
    flag_low_stock,
    flag_critical_risk,
    generate_reorder_watchlist,
    monthly_inventory_value,
    expensive_low_cover_items
)

st.set_page_config(
    page_title="Oncology Inventory Risk Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# STYLING
# ============================================================
st.markdown("""
<style>
    .stApp {
        background-color: #F8FAFC;
    }

    h1, h2, h3 {
        color: #0F172A;
        letter-spacing: -0.02em;
    }

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 1rem;
        max-width: 1500px;
    }

    div[data-testid="stMetric"] {
        background: #FFFFFF;
        padding: 16px 18px;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }

    div[data-testid="stDataFrame"] {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        overflow: hidden;
    }

    .page-note {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 12px 16px;
        color: #475569;
        margin-bottom: 14px;
    }

    .headline-alert {
        background: #FFF7ED;
        border: 1px solid #FED7AA;
        border-radius: 12px;
        padding: 12px 16px;
        color: #9A3412;
        margin: 10px 0 16px 0;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# FORMATTERS
# ============================================================
def fmt_gbp(x):
    try:
        return f"£{float(x):,.2f}"
    except Exception:
        return x

def fmt_int(x):
    try:
        return f"{int(x):,}"
    except Exception:
        return x

def fmt_pct(x):
    try:
        return f"{float(x):.1f}%"
    except Exception:
        return x

def add_risk_status(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "lead_time_days" in out.columns:
        out["risk_status"] = out.apply(
            lambda r: "Critical" if r["days_of_cover"] < r["lead_time_days"]
            else "Warning" if r["days_of_cover"] < r["lead_time_days"] * 2
            else "Monitor",
            axis=1
        )
    else:
        out["risk_status"] = out["days_of_cover"].apply(
            lambda x: "Critical" if x < 2 else "Warning" if x < 7 else "Monitor"
        )
    return out

# ============================================================
# LOAD DATA
# ============================================================
@st.cache_data
def load_data():
    try:
        conn = psycopg2.connect(
            host="localhost",
            port="5433",
            database="Portfolio",
            user="postgres",
            password="@Bubble101tola"
        )
        df = pd.read_sql("SELECT * FROM oncology_inventory_v2;", conn)
        conn.close()
    except Exception:
        df = pd.read_csv(
            r"C:\Users\User\Downloads\oncology_inventory_v2.csv",
            parse_dates=["date", "order_date", "expiry_date"]
        )

    # Normalize column names
    df.columns = df.columns.str.strip().str.lower()

    # Force key date columns
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    if "order_date" in df.columns:
        df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    if "expiry_date" in df.columns:
        df["expiry_date"] = pd.to_datetime(df["expiry_date"], errors="coerce")

    # Optional: ensure numeric columns are numeric where possible
    numeric_cols = [
        "opening_stock", "units_received", "units_used", "closing_stock",
        "reorder_level", "days_of_cover", "lead_time_days", "unit_cost",
        "inventory_value", "stockout_flag", "below_reorder_flag", "month"
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df

df = load_data()

# ============================================================
# SIDEBAR FILTERS
# ============================================================
st.sidebar.markdown("## Filters")

locations = ["All"] + sorted(df["location"].dropna().astype(str).unique().tolist()) if "location" in df.columns else ["All"]
categories = ["All"] + sorted(df["category"].dropna().astype(str).unique().tolist()) if "category" in df.columns else ["All"]
criticalities = ["All"] + sorted(df["criticality_level"].dropna().astype(str).unique().tolist()) if "criticality_level" in df.columns else ["All"]

selected_location = st.sidebar.selectbox("Location", locations)
selected_category = st.sidebar.selectbox("Category", categories)
selected_criticality = st.sidebar.selectbox("Criticality", criticalities)

filtered_df = df.copy()

if selected_location != "All" and "location" in filtered_df.columns:
    filtered_df = filtered_df[filtered_df["location"] == selected_location]

if selected_category != "All" and "category" in filtered_df.columns:
    filtered_df = filtered_df[filtered_df["category"] == selected_category]

if selected_criticality != "All" and "criticality_level" in filtered_df.columns:
    filtered_df = filtered_df[filtered_df["criticality_level"] == selected_criticality]

# ============================================================
# DERIVED TABLES
# ============================================================
snapshot = latest_snapshot(filtered_df)
low_stock = flag_low_stock(filtered_df)
critical_risk = flag_critical_risk(filtered_df)
watchlist = generate_reorder_watchlist(filtered_df)
monthly_value = monthly_inventory_value(filtered_df)

# Keep this portfolio-wide so thresholds stay stable
priority_items = expensive_low_cover_items(df)

category_risk = (
    filtered_df.groupby("category", as_index=False)
    .agg(
        below_reorder_days=("below_reorder_flag", "sum"),
        stockout_days=("stockout_flag", "sum")
    )
    .sort_values("below_reorder_days", ascending=False)
) if {"category", "below_reorder_flag", "stockout_flag"}.issubset(filtered_df.columns) else pd.DataFrame()

location_risk = (
    filtered_df.groupby(["location", "category"], as_index=False)
    .agg(below_reorder_days=("below_reorder_flag", "sum"))
) if {"location", "category", "below_reorder_flag"}.issubset(filtered_df.columns) else pd.DataFrame()

top_watch = watchlist.head(1).copy()

PRIMARY = "#4E79A7"
ACCENT = "#F28E2B"
NEUTRAL = "#94A3B8"

# ============================================================
# HEADER
# ============================================================
st.title("Oncology Inventory Risk Dashboard")
st.caption(
    "Tracks current stock health, critical replenishment exposure, and short-term breach risk "
    "across oncology consumables and reagents."
)

if len(top_watch) > 0:
    row = top_watch.iloc[0]
    st.markdown(
        f"""
        <div class="headline-alert">
        Live alert: <strong>{row['item_name']}</strong> in <strong>{row['location']}</strong>
        is projected to breach safety stock within 14 days
        ({row['days_of_cover']:.1f} days of cover remaining).
        </div>
        """,
        unsafe_allow_html=True
    )

view = st.sidebar.radio(
    "View",
    ["Overview", "Risk Monitor", "Item Deep-Dive"]
)

# ============================================================
# OVERVIEW
# ============================================================
if view == "Overview":
    st.subheader("Overview")
    st.markdown(
        '<div class="page-note">'
        'Use this page for the executive summary: current stock health, current exposure, and the '
        'highest-priority items that combine operational and financial risk.'
        '</div>',
        unsafe_allow_html=True
    )

    total_skus = snapshot["item_id"].nunique() if "item_id" in snapshot.columns else 0
    total_stockouts = int(filtered_df["stockout_flag"].sum()) if "stockout_flag" in filtered_df.columns else 0
    current_low_stock = int((snapshot["closing_stock"] < snapshot["reorder_level"]).sum()) if {"closing_stock", "reorder_level"}.issubset(snapshot.columns) else 0
    current_critical_risk = len(critical_risk)
    projected_breach = len(watchlist)
    total_inventory_value = snapshot["inventory_value"].sum() if "inventory_value" in snapshot.columns else 0

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("SKUs Monitored", fmt_int(total_skus))
    c2.metric("Stockout Events", fmt_int(total_stockouts))
    c3.metric("Current Low-Stock Items", fmt_int(current_low_stock))
    c4.metric("Critical Risk Items", fmt_int(current_critical_risk))
    c5.metric("14-Day Breach Risks", fmt_int(projected_breach))
    c6.metric("Current Inventory Value", fmt_gbp(total_inventory_value))

    filter_label = []
    if selected_location != "All":
        filter_label.append(selected_location)
    if selected_category != "All":
        filter_label.append(selected_category)
    if selected_criticality != "All":
        filter_label.append(selected_criticality)
    title_suffix = " | ".join(filter_label) if filter_label else "All inventory"

    left, right = st.columns([1.25, 1])

    with left:
        st.markdown(f"### Month-end inventory value — {title_suffix}")
        if not monthly_value.empty and {"month", "total_inventory_value"}.issubset(monthly_value.columns):
            fig = px.line(
                monthly_value,
                x="month",
                y="total_inventory_value",
                markers=True
            )
            fig.update_traces(line_color=PRIMARY, marker_color=PRIMARY)
            fig.update_layout(
                template="plotly_white",
                xaxis_title="Month",
                yaxis_title="Month-End Inventory Value (£)",
                yaxis_tickprefix="£",
                margin=dict(l=20, r=20, t=20, b=20),
                height=380,
                showlegend=False
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No monthly inventory value data available for the current filter.")

    with right:
        st.markdown("### Below-reorder exposure by category")
        if not category_risk.empty:
            fig2 = px.bar(
                category_risk,
                y="category",
                x="below_reorder_days",
                orientation="h",
                hover_data=["stockout_days"]
            )
            fig2.update_traces(marker_color=ACCENT)
            fig2.update_layout(
                template="plotly_white",
                xaxis_title="Below-Reorder Events",
                yaxis_title="",
                margin=dict(l=20, r=20, t=20, b=20),
                height=380,
                showlegend=False
            )
            fig2.update_yaxes(categoryorder="total ascending")
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No category exposure data available for the current filter.")

    st.markdown("### High-cost items with weak stock protection (portfolio-wide)")
    priority_display = priority_items.copy()
    if "unit_cost" in priority_display.columns:
        priority_display["unit_cost"] = priority_display["unit_cost"].map(fmt_gbp)
    if "avg_days_of_cover" in priority_display.columns:
        priority_display["avg_days_of_cover"] = priority_display["avg_days_of_cover"].map(lambda x: f"{x:.1f}")
    st.dataframe(priority_display.head(10), use_container_width=True)

# ============================================================
# RISK MONITOR
# ============================================================
elif view == "Risk Monitor":
    st.subheader("Live Operational Risk")
    st.markdown(
        '<div class="page-note">'
        'This page surfaces immediate action areas: items already below reorder level, High-criticality '
        'items with cover below lead time, and items projected to breach their safety buffer soon.'
        '</div>',
        unsafe_allow_html=True
    )

    a, b, c = st.columns(3)
    a.metric("Current Low-Stock Rows", fmt_int(len(low_stock)))
    b.metric("Critical Replenishment Risks", fmt_int(len(critical_risk)))
    c.metric("Projected 14-Day Breach Risks", fmt_int(len(watchlist)))

    st.markdown("### Items already below reorder level")
    low_stock_display = add_risk_status(low_stock)
    if "unit_cost" in low_stock_display.columns:
        low_stock_display["unit_cost"] = low_stock_display["unit_cost"].map(fmt_gbp)
    if "inventory_value" in low_stock_display.columns:
        low_stock_display["inventory_value"] = low_stock_display["inventory_value"].map(fmt_gbp)
    st.dataframe(
        low_stock_display[[
            c for c in [
                "risk_status", "item_name", "category", "criticality_level", "location",
                "closing_stock", "reorder_level", "days_of_cover",
                "lead_time_days", "unit_cost", "inventory_value"
            ] if c in low_stock_display.columns
        ]],
        use_container_width=True
    )

    st.markdown("### High-criticality items that cannot be safely replenished in time")
    critical_display = add_risk_status(critical_risk)
    if "unit_cost" in critical_display.columns:
        critical_display["unit_cost"] = critical_display["unit_cost"].map(fmt_gbp)
    if "inventory_value" in critical_display.columns:
        critical_display["inventory_value"] = critical_display["inventory_value"].map(fmt_gbp)
    st.dataframe(
        critical_display[[
            c for c in [
                "risk_status", "item_name", "category", "location", "closing_stock",
                "reorder_level", "days_of_cover", "lead_time_days",
                "cover_to_lead_ratio", "unit_cost", "inventory_value"
            ] if c in critical_display.columns
        ]],
        use_container_width=True
    )

    st.markdown("### Items projected to breach safety stock within 14 days")
    watch_display = add_risk_status(watchlist)
    if "unit_cost" in watch_display.columns:
        watch_display["unit_cost"] = watch_display["unit_cost"].map(fmt_gbp)
    if "inventory_value" in watch_display.columns:
        watch_display["inventory_value"] = watch_display["inventory_value"].map(fmt_gbp)
    st.dataframe(
        watch_display[[
            c for c in [
                "risk_status", "item_name", "category", "criticality_level", "location",
                "closing_stock", "reorder_level", "safety_buffer",
                "projected_usage_next_14_days", "days_of_cover",
                "lead_time_days", "unit_cost", "inventory_value"
            ] if c in watch_display.columns
        ]],
        use_container_width=True
    )

    st.markdown("### Exposure heatmap: below-reorder events by location and category")
    if "location" in filtered_df.columns and filtered_df["location"].nunique() > 1 and not location_risk.empty:
        heatmap = location_risk.pivot(
            index="location",
            columns="category",
            values="below_reorder_days"
        ).fillna(0)

        fig3 = px.imshow(
            heatmap,
            text_auto=True,
            aspect="auto",
            color_continuous_scale="Blues"
        )
        fig3.update_layout(
            template="plotly_white",
            margin=dict(l=20, r=20, t=20, b=20),
            height=420
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("Select 'All' locations to view the exposure heatmap.")

# ============================================================
# ITEM DEEP-DIVE
# ============================================================
elif view == "Item Deep-Dive":
    st.subheader("Item Risk History")
    st.markdown(
        '<div class="page-note">'
        'Inspect how stock moved over time for any item-location pair, including reorder threshold '
        'pressure, stockout timing, and days-of-cover deterioration.'
        '</div>',
        unsafe_allow_html=True
    )

    if filtered_df.empty:
        st.warning("No data available for the current filters.")
    else:
        left, right = st.columns([1, 1])

        with left:
            item_options = sorted(filtered_df["item_name"].dropna().astype(str).unique().tolist())
            selected_item = st.selectbox("Item", item_options)

        item_df_all = filtered_df[filtered_df["item_name"] == selected_item].copy()

        with right:
            item_locations = sorted(item_df_all["location"].dropna().astype(str).unique().tolist())
            selected_item_location = st.selectbox("Location", item_locations)

        item_df = item_df_all[item_df_all["location"] == selected_item_location].sort_values("date")
        latest_item_row = item_df.sort_values("date").tail(1).iloc[0]

        stockout_days = int(item_df["stockout_flag"].sum()) if "stockout_flag" in item_df.columns else 0
        cover_to_lead = (
            latest_item_row["days_of_cover"] / max(latest_item_row["lead_time_days"], 1)
            if "lead_time_days" in latest_item_row and pd.notna(latest_item_row["lead_time_days"])
            else 0
        )

        k1, k2, k3, k4, k5, k6 = st.columns(6)
        k1.metric("Current Closing Stock", fmt_int(latest_item_row["closing_stock"]))
        k2.metric("Reorder Level", fmt_int(latest_item_row["reorder_level"]))
        k3.metric("Days of Cover", f"{latest_item_row['days_of_cover']:.1f}")
        k4.metric("Lead Time", fmt_int(latest_item_row["lead_time_days"]))
        k5.metric("Stockout Days", fmt_int(stockout_days))
        k6.metric("Cover / Lead Ratio", f"{cover_to_lead:.2f}x")

        st.markdown("### Stock trend with reorder threshold and stockout points")
        stockouts = item_df[item_df["stockout_flag"] == 1] if "stockout_flag" in item_df.columns else pd.DataFrame()

        fig4 = go.Figure()
        fig4.add_trace(go.Scatter(
            x=item_df["date"],
            y=item_df["opening_stock"],
            mode="lines",
            name="Opening Stock",
            line=dict(color=PRIMARY, width=3)
        ))
        fig4.add_trace(go.Scatter(
            x=item_df["date"],
            y=[item_df["reorder_level"].iloc[0]] * len(item_df),
            mode="lines",
            name="Reorder Level",
            line=dict(color=NEUTRAL, dash="dash")
        ))
        if not stockouts.empty:
            fig4.add_trace(go.Scatter(
                x=stockouts["date"],
                y=stockouts["closing_stock"],
                mode="markers",
                name="Stockout Event",
                marker=dict(size=9, color=ACCENT)
            ))
        fig4.update_layout(
            template="plotly_white",
            xaxis_title="Date",
            yaxis_title="Stock Level",
            height=420,
            margin=dict(l=20, r=20, t=20, b=20)
        )
        st.plotly_chart(fig4, use_container_width=True)

        st.markdown("### Days of cover trend")
        fig5 = px.line(
            item_df,
            x="date",
            y="days_of_cover"
        )
        fig5.update_traces(line_color=ACCENT)
        fig5.update_layout(
            template="plotly_white",
            xaxis_title="Date",
            yaxis_title="Days of Cover",
            height=340,
            margin=dict(l=20, r=20, t=20, b=20),
            showlegend=False
        )
        st.plotly_chart(fig5, use_container_width=True)

        st.markdown("### Recent operational detail")
        recent_cols = [
            "date", "opening_stock", "units_received", "units_used",
            "closing_stock", "reorder_level", "days_of_cover",
            "stockout_flag", "below_reorder_flag"
        ]
        recent_cols = [c for c in recent_cols if c in item_df.columns]
        st.dataframe(item_df[recent_cols].tail(15), use_container_width=True)