-- =========================================
-- SECTION 2: CRITICAL RISK EXPOSURE
-- =========================================

-- 1. Share of total stockouts from High-criticality items
-- What this does:
-- Calculates how much of all stockout events came from High-criticality items.
-- Why it matters:
-- Gives a headline metric showing whether the most serious failures are concentrated in critical stock.

SELECT
    SUM(stockout_flag) AS total_stockout_days,
    SUM(CASE WHEN criticality_level = 'High' THEN stockout_flag ELSE 0 END) AS high_criticality_stockout_days,
    ROUND(
        100.0 * SUM(CASE WHEN criticality_level = 'High' THEN stockout_flag ELSE 0 END)
        / NULLIF(SUM(stockout_flag), 0),
        2
    ) AS pct_stockouts_from_high_items
FROM oncology_inventory_v2;


-- 2. Share of total below-reorder events from High-criticality items
-- What this does:
-- Calculates how much of all below-reorder pressure came from High-criticality items.
-- Why it matters:
-- Shows whether early warning risk is concentrated in clinically important items.

SELECT
    SUM(below_reorder_flag) AS total_below_reorder_days,
    SUM(CASE WHEN criticality_level = 'High' THEN below_reorder_flag ELSE 0 END) AS high_criticality_below_reorder_days,
    ROUND(
        100.0 * SUM(CASE WHEN criticality_level = 'High' THEN below_reorder_flag ELSE 0 END)
        / NULLIF(SUM(below_reorder_flag), 0),
        2
    ) AS pct_below_reorder_from_high_items
FROM oncology_inventory_v2;


-- 3. High-criticality items — below-reorder and stockout summary
-- What this does:
-- Summarises repeated low-stock and stockout exposure for High-criticality items by location.
-- Why it matters:
-- Helps identify which critical items are repeatedly being allowed to drift into risk.

SELECT
    item_id,
    item_name,
    category,
    location,
    SUM(below_reorder_flag) AS below_reorder_days,
    SUM(stockout_flag) AS stockout_days,
    ROUND(AVG(days_of_cover), 1) AS avg_days_of_cover,
    ROUND(MIN(days_of_cover), 1) AS min_days_of_cover,
    ROUND(100.0 * SUM(below_reorder_flag) / COUNT(*), 2) AS below_reorder_rate_pct
FROM oncology_inventory_v2
WHERE criticality_level = 'High'
GROUP BY item_id, item_name, category, location
ORDER BY stockout_days DESC, below_reorder_days DESC;


-- 4. High-criticality stockout events — full detail
-- What this does:
-- Shows each High-criticality stockout event with operational context.
-- Why it matters:
-- Useful for root-cause analysis, disruption narratives, and dashboard drill-down.

SELECT
    date,
    item_name,
    category,
    location,
    opening_stock,
    units_used,
    closing_stock,
    days_of_cover,
    demand_driver,
    supplier
FROM oncology_inventory_v2
WHERE criticality_level = 'High'
  AND stockout_flag = 1
ORDER BY date, item_name;


-- 5. Critical risk by location
-- What this does:
-- Compares High-criticality and Medium-criticality risk pressure across locations.
-- Why it matters:
-- Shows which location has the most serious operational exposure.

SELECT
    location,
    SUM(CASE WHEN criticality_level = 'High' THEN below_reorder_flag ELSE 0 END) AS high_crit_below_reorder,
    SUM(CASE WHEN criticality_level = 'High' THEN stockout_flag ELSE 0 END) AS high_crit_stockouts,
    SUM(CASE WHEN criticality_level = 'Medium' THEN below_reorder_flag ELSE 0 END) AS med_crit_below_reorder,
    ROUND(
        100.0 * SUM(CASE WHEN criticality_level = 'High' THEN below_reorder_flag ELSE 0 END)
        / NULLIF(SUM(CASE WHEN criticality_level = 'High' THEN 1 ELSE 0 END), 0),
        2
    ) AS high_crit_below_reorder_rate_pct
FROM oncology_inventory_v2
GROUP BY location
ORDER BY high_crit_stockouts DESC, high_crit_below_reorder DESC;


-- 6. Structurally under-protected items
-- What this does:
-- Identifies items where average days of cover is lower than supplier lead time.
-- Why it matters:
-- These items may be impossible to rescue in time once stock runs low.

SELECT
    item_id,
    item_name,
    criticality_level,
    location,
    lead_time_days,
    ROUND(AVG(days_of_cover), 1) AS avg_days_of_cover,
    SUM(stockout_flag) AS stockout_days,
    SUM(below_reorder_flag) AS below_reorder_days
FROM oncology_inventory_v2
GROUP BY item_id, item_name, criticality_level, location, lead_time_days
HAVING AVG(days_of_cover) < lead_time_days
ORDER BY criticality_level DESC, avg_days_of_cover ASC;


-- 7. Demand driver breakdown for High-criticality risk
-- What this does:
-- Breaks down High-criticality below-reorder and stockout events by demand driver.
-- Why it matters:
-- Helps explain whether severe risk came from routine pressure, spikes, or supply-related causes.

SELECT
    demand_driver,
    COUNT(*) AS records,
    SUM(stockout_flag) AS stockout_days,
    SUM(below_reorder_flag) AS below_reorder_days
FROM oncology_inventory_v2
WHERE criticality_level = 'High'
GROUP BY demand_driver
ORDER BY stockout_days DESC, below_reorder_days DESC;


-- 8. Latest-date High-criticality risk snapshot
-- What this does:
-- Shows High-criticality items below reorder level on the latest available date.
-- Why it matters:
-- Useful for a live watchlist in the dashboard.

SELECT
    date,
    item_name,
    category,
    location,
    supplier,
    closing_stock,
    reorder_level,
    ROUND(days_of_cover, 2) AS days_of_cover,
    lead_time_days
FROM oncology_inventory_v2
WHERE date = (SELECT MAX(date) FROM oncology_inventory_v2)
  AND criticality_level = 'High'
  AND below_reorder_flag = 1
ORDER BY days_of_cover ASC, closing_stock ASC;


-- 9. Top 3 High-criticality stockout offenders
-- What this does:
-- Pulls the three High-criticality items with the highest stockout counts.
-- Why it matters:
-- Good for dashboard headlines and README summary.

SELECT
    item_name,
    category,
    SUM(stockout_flag) AS stockout_days
FROM oncology_inventory_v2
WHERE criticality_level = 'High'
GROUP BY item_name, category
ORDER BY stockout_days DESC
LIMIT 3;