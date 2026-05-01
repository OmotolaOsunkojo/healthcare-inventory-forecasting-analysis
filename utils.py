"""
utils.py — Oncology Inventory Monitoring & Decision Support
============================================================
Reusable analytics functions consumed by:
  - analysis notebook  (forecasting + EDA)
  - Streamlit dashboard (live risk tables + KPI cards)

All functions accept the full inventory DataFrame and return
a clean, ready-to-display DataFrame.

Loading the data
----------------
    import pandas as pd
    from utils import *

    df = pd.read_csv(
        "data/oncology_inventory_v2.csv",
        parse_dates=["date", "order_date", "expiry_date"]
    )
"""

import pandas as pd
import numpy as np


# ── INTERNAL HELPERS ─────────────────────────────────────────────────────────

def _criticality_sort(df: pd.DataFrame) -> pd.DataFrame:
    """Sort a DataFrame by criticality (High first) then days_of_cover ascending."""
    order = {"High": 0, "Medium": 1, "Low": 2}
    df = df.copy()
    df["_crit_rank"] = df["criticality_level"].map(order)
    df = df.sort_values(["_crit_rank", "days_of_cover"], ascending=[True, True])
    return df.drop(columns="_crit_rank")


# ── 1. LATEST SNAPSHOT ────────────────────────────────────────────────────────

def latest_snapshot(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return the most recent row for each item-location combination.
    This is the 'current position' view — used by all alert and
    dashboard functions.

    Returns 46 rows for this dataset (25 items × up to 4 locations).
    """
    return (
        df.sort_values("date")
          .groupby(["item_id", "item_name", "location"], as_index=False)
          .tail(1)
          .reset_index(drop=True)
    )


# ── 2. VOLATILITY CLASSIFICATION ──────────────────────────────────────────────

def classify_volatility(df: pd.DataFrame) -> pd.DataFrame:
    """
    Classify each item by usage stability using the coefficient of variation (CV).
    CV = std(units_used) / mean(units_used)

    Thresholds are calibrated for healthcare consumables, which have
    higher inherent variability than general inventory:

        Moderate  CV <= 0.50   — forecastable with rolling averages
        Volatile  CV  > 0.50   — monitor with alert rules, not simple forecasts

    Note: no item in this dataset has CV < 0.41, so the 'Stable'
    tier is not active — this is expected for clinical consumables
    subject to demand spikes, weekend effects, and seasonal variation.

    Returns one row per item with columns:
        item_id, item_name, mean_units_used, std_units_used, cv, volatility_class
    """
    vol = (
        df.groupby(["item_id", "item_name"], as_index=False)
          .agg(
              mean_units_used=("units_used", "mean"),
              std_units_used=("units_used", "std"),
          )
    )

    vol["cv"] = (
        vol["std_units_used"]
        / vol["mean_units_used"].replace(0, np.nan)
    )

    def _label(cv):
        if pd.isna(cv):      return "No/Low Usage"
        elif cv <= 0.50:     return "Moderate"
        else:                return "Volatile"

    vol["volatility_class"] = vol["cv"].apply(_label)

    return vol.sort_values("cv")


# ── 3. FORECAST BASE ──────────────────────────────────────────────────────────

def build_forecast_base(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build a 14-day rolling demand forecast for Moderate items,
    calculated per item-location so Oncology Unit (1.4x multiplier)
    gets a higher projected usage than Pharmacy.

    Logic:
        - Uses the last 14 days of actual usage per item-location
        - Averages daily usage across those 14 days
        - Projects forward: projected_usage_next_14_days = avg * 14

    Volatile items are excluded — they require alert-based monitoring
    (see flag_critical_risk) rather than rolling average forecasting.

    Returns one row per item-location with columns:
        item_id, item_name, location, avg_14d_daily_use,
        projected_usage_next_14_days, volatility_class
    """
    vol = classify_volatility(df)
    forecast_item_ids = vol.loc[
        vol["volatility_class"] == "Moderate", "item_id"
    ].tolist()

    latest_date = df["date"].max()
    window_start = latest_date - pd.Timedelta(days=13)
    recent = df[df["date"] >= window_start]

    base = (
        recent[recent["item_id"].isin(forecast_item_ids)]
        .groupby(["item_id", "item_name", "location"], as_index=False)
        .agg(avg_14d_daily_use=("units_used", "mean"))
    )

    base["projected_usage_next_14_days"] = (
        base["avg_14d_daily_use"] * 14
    ).round(1)

    base = base.merge(
        vol[["item_id", "volatility_class"]],
        on="item_id",
        how="left"
    )

    return base.sort_values(
        ["item_name", "location"]
    ).reset_index(drop=True)


# ── 4. REORDER WATCHLIST ──────────────────────────────────────────────────────

def generate_reorder_watchlist(df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate a proactive 14-day reorder watchlist.

    An item-location is flagged when:
        projected_usage_next_14_days > (closing_stock - reorder_level)

    i.e. projected demand will consume the current safety buffer
    within the next 14 days, pushing stock below the reorder point.

    Only Moderate items are forecast. Volatile items are already
    surfaced by flag_critical_risk.

    Returns flagged rows sorted by criticality, then days_of_cover.
    """
    snapshot = latest_snapshot(df)
    forecast = build_forecast_base(df)

    # Merge on item_id + location to preserve per-location usage differences
    watchlist = snapshot.merge(
        forecast[["item_id", "location", "projected_usage_next_14_days"]],
        on=["item_id", "location"],
        how="left"
    )

    watchlist["projected_usage_next_14_days"] = (
        watchlist["projected_usage_next_14_days"].fillna(0)
    )

    watchlist["safety_buffer"] = (
        watchlist["closing_stock"] - watchlist["reorder_level"]
    )

    watchlist["risk_within_14_days"] = (
        watchlist["projected_usage_next_14_days"] > watchlist["safety_buffer"]
    )

    result = watchlist[watchlist["risk_within_14_days"]].copy()

    cols = [
        "item_id", "item_name", "category", "criticality_level",
        "location", "closing_stock", "reorder_level", "safety_buffer",
        "projected_usage_next_14_days", "days_of_cover", "lead_time_days",
        "unit_cost", "inventory_value",
    ]
    result = result[[c for c in cols if c in result.columns]]

    return _criticality_sort(result).reset_index(drop=True)


# ── 5. LOW STOCK FLAG ─────────────────────────────────────────────────────────

def flag_low_stock(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return item-location rows where current closing_stock < reorder_level.
    Sorted by criticality, then days_of_cover (most urgent first).
    """
    snapshot = latest_snapshot(df)
    result = snapshot[
        snapshot["closing_stock"] < snapshot["reorder_level"]
    ].copy()

    cols = [
        "item_id", "item_name", "category", "criticality_level",
        "location", "closing_stock", "reorder_level", "days_of_cover",
        "lead_time_days", "unit_cost", "inventory_value",
    ]
    result = result[[c for c in cols if c in result.columns]]

    return _criticality_sort(result).reset_index(drop=True)


# ── 6. CRITICAL RISK FLAG ─────────────────────────────────────────────────────

def flag_critical_risk(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return High-criticality items where days_of_cover < lead_time_days.

    These items cannot be safely rescued once stock runs low —
    the order would arrive after the stockout has already occurred.
    This is the most operationally serious alert tier.

    Sorted by days_of_cover ascending (most urgent first).
    """
    snapshot = latest_snapshot(df)

    result = snapshot[
        (snapshot["criticality_level"] == "High") &
        (snapshot["days_of_cover"] < snapshot["lead_time_days"])
    ].copy()

    result["cover_to_lead_ratio"] = (
        result["days_of_cover"] / result["lead_time_days"].replace(0, np.nan)
    ).round(2)

    cols = [
        "item_id", "item_name", "category", "location",
        "closing_stock", "reorder_level", "days_of_cover",
        "lead_time_days", "cover_to_lead_ratio",
        "unit_cost", "inventory_value",
    ]
    result = result[[c for c in cols if c in result.columns]]

    return result.sort_values(
        ["days_of_cover", "closing_stock"], ascending=[True, True]
    ).reset_index(drop=True)


# ── 7. STOCKOUT RATE ──────────────────────────────────────────────────────────

def calculate_stockout_rate(
    df: pd.DataFrame,
    group_by: str = "item_name"
) -> pd.DataFrame:
    """
    Calculate stockout frequency as a % of total records.

    group_by options: "item_name", "category", "location", "supplier"

    Returns columns:
        {group_by}, total_records, stockout_days, stockout_rate_pct
    """
    valid_groups = ["item_name", "category", "location", "supplier"]
    if group_by not in valid_groups:
        raise ValueError(f"group_by must be one of {valid_groups}")

    result = (
        df.groupby(group_by, as_index=False)
          .agg(
              total_records=("stockout_flag", "count"),
              stockout_days=("stockout_flag", "sum"),
          )
    )

    result["stockout_rate_pct"] = np.where(
        result["total_records"] > 0,
        (100 * result["stockout_days"] / result["total_records"]).round(2),
        0,
    )

    return result.sort_values("stockout_rate_pct", ascending=False).reset_index(drop=True)


# ── 8. VALUE AT RISK ──────────────────────────────────────────────────────────

def value_at_risk(df: pd.DataFrame) -> pd.DataFrame:
    """
    Return items currently below reorder level and the inventory
    value tied up in those at-risk positions.

    value_at_risk = closing_stock * unit_cost for below-reorder rows.

    Sorted by value_at_risk descending (highest financial exposure first).
    """
    snapshot = latest_snapshot(df)
    result = snapshot[
        snapshot["closing_stock"] < snapshot["reorder_level"]
    ].copy()

    result["value_at_risk"] = (
        result["closing_stock"] * result["unit_cost"]
    ).round(2)

    cols = [
        "item_id", "item_name", "category", "criticality_level",
        "location", "closing_stock", "reorder_level",
        "unit_cost", "inventory_value", "value_at_risk",
        "days_of_cover",
    ]
    result = result[[c for c in cols if c in result.columns]]

    return result.sort_values("value_at_risk", ascending=False).reset_index(drop=True)


# ── 9. MONTHLY INVENTORY VALUE ────────────────────────────────────────────────

def monthly_inventory_value(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate total inventory value on the last available date of each month.
    Used for month-end trend charts.

    Returns columns: month, total_inventory_value
    """
    month_end = (
        df.sort_values("date")
          .groupby(["month", "item_id", "item_name", "location"], as_index=False)
          .tail(1)
    )

    result = (
        month_end.groupby("month", as_index=False)["inventory_value"]
        .sum()
        .rename(columns={"inventory_value": "total_inventory_value"})
    )

    result["total_inventory_value"] = result["total_inventory_value"].round(2)

    return result


# ── 10. EXPENSIVE LOW-COVER ITEMS ─────────────────────────────────────────────

def expensive_low_cover_items(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identify items that combine high unit cost with low average days of cover.
    These are the highest combined financial + operational risk items.

    Methodology: items above the median unit_cost AND below the median
    avg_days_of_cover across all items in the dataset.

    Returns columns:
        item_id, item_name, category, avg_days_of_cover, unit_cost,
        below_reorder_days, stockout_days
    """
    summary = (
        df.groupby(["item_id", "item_name", "category"], as_index=False)
          .agg(
              avg_days_of_cover=("days_of_cover", "mean"),
              unit_cost=("unit_cost", "mean"),
              below_reorder_days=("below_reorder_flag", "sum"),
              stockout_days=("stockout_flag", "sum"),
          )
    )

    summary["avg_days_of_cover"] = summary["avg_days_of_cover"].round(1)
    summary["unit_cost"] = summary["unit_cost"].round(2)

    cost_median  = summary["unit_cost"].median()
    cover_median = summary["avg_days_of_cover"].median()

    result = summary[
        (summary["unit_cost"]          > cost_median) &
        (summary["avg_days_of_cover"]  < cover_median)
    ].copy()

    return result.sort_values(
        ["unit_cost", "avg_days_of_cover"],
        ascending=[False, True]
    ).reset_index(drop=True)