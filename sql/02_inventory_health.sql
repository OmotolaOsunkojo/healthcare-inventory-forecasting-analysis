-- =========================================
-- SECTION 1: INVENTORY HEALTH
-- =========================================

-- 1. Overall stockout rate and below-reorder rate
-- What this does:
-- Gives a baseline view of how often inventory was in a risky position.
-- Why it matters:
-- Stockout rate shows failure events; below-reorder rate shows earlier warning pressure.

SELECT
    COUNT(*) AS total_records,
    SUM(stockout_flag) AS total_stockout_days,
    SUM(below_reorder_flag) AS total_below_reorder_days,
    ROUND(100.0 * SUM(stockout_flag) / COUNT(*), 2) AS stockout_rate_pct,
    ROUND(100.0 * SUM(below_reorder_flag) / COUNT(*), 2) AS below_reorder_rate_pct
FROM oncology_inventory_v2;


-- 2. Stockout rate and below-reorder rate by category
-- What this does:
-- Shows which categories carry the most inventory risk.
-- Why it matters:
-- Helps identify whether risk is concentrated in PPE, Reagents, Sample Collection, etc.

SELECT
    category,
    COUNT(*) AS total_records,
    SUM(stockout_flag) AS stockout_days,
    SUM(below_reorder_flag) AS below_reorder_days,
    ROUND(100.0 * SUM(stockout_flag) / COUNT(*), 2) AS stockout_rate_pct,
    ROUND(100.0 * SUM(below_reorder_flag) / COUNT(*), 2) AS below_reorder_rate_pct
FROM oncology_inventory_v2
GROUP BY category
ORDER BY below_reorder_rate_pct DESC;


-- 3. Items with the most repeated below-reorder events
-- What this does:
-- Ranks items by repeated below-reorder pressure.
-- Why it matters:
-- Helps identify chronically risky items, not just one-off incidents.

SELECT
    item_id,
    item_name,
    category,
    criticality_level,
    SUM(below_reorder_flag) AS below_reorder_days,
    SUM(stockout_flag) AS stockout_days,
    ROUND(100.0 * SUM(below_reorder_flag) / COUNT(*), 2) AS below_reorder_rate_pct,
    ROUND(AVG(days_of_cover), 1) AS avg_days_of_cover
FROM oncology_inventory_v2
GROUP BY item_id, item_name, category, criticality_level
ORDER BY below_reorder_days DESC
LIMIT 15;


-- 4. Average days of cover by location
-- What this does:
-- Shows how much stock buffer each location tends to operate with.
-- Why it matters:
-- Lower days of cover means tighter stock margins and higher vulnerability.

SELECT
    location,
    ROUND(AVG(days_of_cover), 1) AS avg_days_of_cover,
    ROUND(MIN(days_of_cover), 1) AS min_days_of_cover,
    SUM(stockout_flag) AS stockout_days,
    SUM(below_reorder_flag) AS below_reorder_days
FROM oncology_inventory_v2
GROUP BY location
ORDER BY avg_days_of_cover ASC;


-- 5. Monthly below-reorder trend
-- What this does:
-- Tracks below-reorder and stockout pressure across the year by month.
-- Why it matters:
-- Helps show whether inventory health improved or worsened over time.

ELECT
    month,
    COUNT(*) AS total_records,
    SUM(beloSw_reorder_flag) AS below_reorder_days,
    SUM(stockout_flag) AS stockout_days,
    ROUND(100.0 * SUM(below_reorder_flag) / COUNT(*), 2) AS below_reorder_rate_pct
FROM oncology_inventory_v2
GROUP BY month
ORDER BY month;


-- 6. Days-of-cover distribution buckets
-- What this does:
-- Groups records into stock cover ranges.
-- Why it matters:
-- Helps show whether most stock positions are healthy or dangerously thin.

SELECT
    CASE
        WHEN days_of_cover = 0 THEN '0 - Stockout'
        WHEN days_of_cover < 7 THEN '1-6 days'
        WHEN days_of_cover < 14 THEN '7-13 days'
        WHEN days_of_cover < 30 THEN '14-29 days'
        ELSE '30+ days'
    END AS cover_bucket,
    COUNT(*) AS record_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM oncology_inventory_v2
GROUP BY cover_bucket
ORDER BY cover_bucket;


-- 7. Current below-reorder snapshot (latest available date)
-- What this does:
-- Shows which items are below reorder level on the latest date in the dataset.
-- Why it matters:
-- Useful for the dashboard and for a current operational watchlist.

SELECT
    date,
    item_name,
    category,
    criticality_level,
    location,
    closing_stock,
    reorder_level,
    ROUND(days_of_cover, 2) AS days_of_cover,
    supplier
FROM oncology_inventory_v2
WHERE date = (SELECT MAX(date) FROM oncology_inventory_v2)
  AND below_reorder_flag = 1
ORDER BY criticality_level DESC, days_of_cover ASC, closing_stock ASC;