-- =========================================
-- CREATE RAW ONCOLOGY INVENTORY TABLE
-- =========================================

DROP TABLE IF EXISTS oncology_inventory_v2;

CREATE TABLE oncology_inventory_v2 (
    date DATE,
    month INT,
    week_number INT,
    item_id TEXT,
    item_name TEXT,
    category TEXT,
    criticality_level TEXT,
    location TEXT,
    supplier TEXT,
    lead_time_days INT,
    order_date DATE,
    opening_stock INT,
    units_received INT,
    units_used INT,
    closing_stock INT,
    reorder_level INT,
    unit_cost NUMERIC(10,2),
    expiry_date DATE,
    inventory_value NUMERIC(12,2),
    days_of_cover NUMERIC(10,2),
    demand_driver TEXT,
    stockout_flag INT,
    below_reorder_flag INT
);