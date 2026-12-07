-- database: ../../../benchmark_b.db
-- ShelfWise Medical
-- T-17: Design B - Trigger-maintained stock summary
-- Apply only to benchmark_b.db.

PRAGMA foreign_keys = ON;

BEGIN IMMEDIATE;

-- 1. Create a table for precomputed physical stock.
-- Each batch can have stock in multiple locations.

CREATE TABLE stock_summary (
    batch_id INTEGER NOT NULL
        REFERENCES batch(batch_id),

    location_id INTEGER NOT NULL
        REFERENCES location(location_id),

    on_hand_qty INTEGER NOT NULL DEFAULT 0,

    PRIMARY KEY (batch_id, location_id)
) STRICT;


-- 2. Initialize stock from existing movement history.
-- This calculation is performed once during setup.

INSERT INTO stock_summary (
    batch_id,
    location_id,
    on_hand_qty
)
SELECT
    batch_id,
    location_id,
    SUM(qty)
FROM stock_movement
GROUP BY batch_id, location_id;


-- 3. Maintain stock incrementally.
-- Every successfully inserted movement updates
-- only its corresponding batch and location.

CREATE TRIGGER trg_stock_summary_insert
AFTER INSERT ON stock_movement
FOR EACH ROW
BEGIN
    INSERT INTO stock_summary (
        batch_id,
        location_id,
        on_hand_qty
    )
    VALUES (
        NEW.batch_id,
        NEW.location_id,
        NEW.qty
    )
    ON CONFLICT (batch_id, location_id)
    DO UPDATE SET
        on_hand_qty =
            stock_summary.on_hand_qty + NEW.qty;
END;

COMMIT;