## Dashboard Walkthrough

The dashboard is designed to support two audiences at once:

- **Decision-makers**, who need a fast view of current stock health and where operational risk is concentrated
- **Operators and analysts**, who need to drill into the exact items, locations, and risk conditions driving that exposure

It is structured into three views: **Overview**, **Live Operational Risk**, and **Item Risk History**.

---

## 1. Overview

The **Overview** page is the executive summary layer of the dashboard.  
It answers four core questions:

- How large is the inventory estate being monitored?
- How much stockout exposure has occurred historically?
- How many items are currently at risk?
- Which item groups combine operational fragility with financial importance?

The KPI row surfaces the most important top-line metrics:
- total SKUs monitored
- historical stockout events
- current low-stock items
- critical risk items
- projected 14-day breach risks
- current inventory value

Below that, the dashboard shows:
- a **month-end inventory value trend**, which gives a portfolio-level view of how stock value changed across the year
- a **below-reorder exposure by category chart**, which identifies where low-stock pressure is most concentrated
- a **high-cost / low-cover table**, which highlights items that are both financially significant and operationally fragile

This page is intended to help a reviewer understand the overall stock position before moving into detailed risk analysis.

### Screenshot
![Overview](screenshots/overview.png)

---

## 2. Live Operational Risk

The **Live Operational Risk** page is the action layer of the dashboard.  
It focuses on what needs attention now.

This view breaks risk into three levels:

### a. Items already below reorder level
These are items whose current closing stock is already below the defined reorder threshold.  
This is the most immediate inventory control signal, because the item has already moved into a below-safe-stock state.

The table includes:
- risk status
- item and category
- criticality
- location
- current stock
- reorder level
- days of cover
- lead time
- cost and inventory value

### Screenshot
![Risk Overview](screenshots/risk-overview.png)

### b. High-criticality items that cannot be safely replenished in time
This table is the most operationally serious view in the dashboard.

It flags **High-criticality items where current days of cover are below supplier lead time**.  
In practical terms, this means the available stock is likely to run out before replenishment can realistically arrive.

The `cover_to_lead_ratio` field makes that relationship easier to interpret:
- values **below 1.0x** indicate structurally unsafe cover
- the lower the ratio, the more urgent the exposure

### Screenshot
![High Criticality Items](screenshots/high-criticality-items.png)

### c. Items projected to breach safety stock within 14 days
This section introduces a forward-looking monitoring layer.

Using recent item-location demand patterns, the dashboard estimates projected usage over the next 14 days and compares that against the current safety buffer:

`Safety Buffer = Closing Stock - Reorder Level`

If projected usage is expected to consume that buffer, the item is flagged into the 14-day breach watchlist.

This makes the dashboard proactive rather than purely reactive.

### d. Exposure heatmap
The heatmap summarises below-reorder exposure by **location × category**.

It helps answer:
- which operational units carry the heaviest low-stock burden
- which product categories are driving that burden
- whether risk is concentrated or broadly distributed across the estate

### Screenshot
![Exposure Heatmap](screenshots/heatmap.png)

---

## 3. Item Risk History

The **Item Risk History** page is the drill-down layer of the dashboard.

It allows the user to select any item-location pair and inspect how stock health evolved over time.

This view is especially useful for understanding whether an item’s risk profile reflects:
- sustained under-protection
- repeated sharp demand swings
- delayed replenishment
- or temporary deterioration followed by recovery

At the top of the page, the selected item-location pair is summarised using:
- current closing stock
- reorder level
- days of cover
- lead time
- stockout days
- cover / lead ratio

### Screenshot
![Item Deep-Dive](screenshots/item-deep-dive.png)

### Stock trend with reorder threshold
This chart shows opening stock over time, with the reorder level overlaid as a reference line.

It is designed to make three patterns visible:
- whether stock is trending down structurally
- whether replenishment cycles are stabilising the item
- whether inventory regularly approaches or crosses the reorder threshold

### Days of cover trend
The second chart tracks **days of cover** across time.

This is often more interpretable than raw stock because it normalises stock position relative to consumption.  
It answers the operational question: **how long can this item continue to support demand if usage continues at its current rate?**

### Screenshot
![Days of Cover Trend](screenshots/days-of-cover-trend.png)

### Recent operational detail
The final table shows the most recent daily history for the selected item-location pair, including:
- stock opening and closing position
- units received
- units used
- reorder level
- days of cover
- stockout and below-reorder flags

This supports traceability and makes the dashboard useful not just for presentation, but for investigation.

---

## Why the dashboard is structured this way

The dashboard follows a deliberate decision-support flow:

1. **Overview** → understand the scale and concentration of risk  
2. **Live Operational Risk** → identify which items require action now  
3. **Item Risk History** → investigate the history and mechanics behind a specific risk signal

This structure makes the tool useful both as a portfolio project and as a practical operational dashboard.