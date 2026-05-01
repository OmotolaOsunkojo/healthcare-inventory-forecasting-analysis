# Oncology Inventory Risk Dashboard

A healthcare inventory analytics project that monitors stock health, flags critical replenishment risk, and identifies items likely to breach safety stock within the next 14 days.

This project combines SQL-style operational analysis, Python forecasting logic, and a Streamlit dashboard to support proactive inventory decision-making in a clinical setting.

---

## Project Objective

Healthcare inventory failures are not just operational issues — they can directly affect service continuity and patient care.

This project was built to answer three practical questions:

1. Which items are currently at risk?
2. Which high-criticality items cannot be replenished in time based on current stock cover vs supplier lead time?
3. Which items are likely to fall below reorder level soon, based on recent usage patterns?

The result is a dashboard that supports both executive monitoring and day-to-day operational review.

---

## Key Features

### 1. Executive Overview
- Total SKUs monitored
- Current low-stock items
- Critical replenishment risks
- 14-day projected breach risks
- Current inventory value
- Month-end inventory value trend
- Category-level low-stock exposure
- Portfolio-wide high-cost / low-cover priority items

### 2. Live Risk Monitor
- Items already below reorder level
- High-criticality items with days of cover below lead time
- 14-day reorder breach watchlist
- Location × category exposure heatmap

### 3. Item Deep-Dive
- Opening stock trend over time
- Reorder threshold overlay
- Stockout event markers
- Days-of-cover trend
- Recent operational history for any item-location combination

---

## Analytical Logic

### Inventory Health
The project establishes a baseline view of stock exposure across the year:
- stockout frequency
- below-reorder frequency
- category-level risk concentration
- repeated low-stock offenders

### Critical Risk Exposure
High-criticality items are isolated to identify:
- items below safe stock levels
- items with insufficient cover relative to lead time
- locations with the highest operational exposure

### Replenishment Performance
The project evaluates whether replenishment is happening at the right time by looking at:
- emergency restocks
- structural under-protection
- supplier disruption impact
- cover-to-lead risk

### Forecasting and Watchlisting
Items are classified by usage volatility using coefficient of variation:
- Moderate items are forecast using a 14-day rolling average
- Volatile items are monitored through alert logic rather than simple forecasting

A proactive watchlist is then created by flagging item-location combinations where projected usage is expected to consume the current safety buffer within the next 14 days.

---

## Notable Findings

Examples of insights surfaced through the analysis include:

- Most stockout exposure is concentrated in high-criticality items
- Oncology Unit and Laboratory carry the highest operational risk burden
- Several reagent items combine high cost with weak stock protection
- Some items have current days of cover below supplier lead time, meaning they cannot be safely replenished before stockout risk materializes
- Short-term watchlisting reveals which item-location pairs are likely to breach reorder thresholds next

---

## Tech Stack

- **Python**
- **Pandas**
- **Plotly**
- **Streamlit**
- **PostgreSQL / psycopg2** (optional local connection)
- **Jupyter Notebook** for exploratory analysis

---

## Project Structure

```text
healthcare-inventory-forecasting-analysis/
├── app.py
├── utils.py
├── data/
│   └── oncology_inventory_v2.csv
├── notebooks/
│   └── inventory_analysis.ipynb
├── sql/
├── visuals/
├── requirements.txt
├── .gitignore
└── README.md