-- database: ../../../benchmark_b.db
-- T-17: Verify stock equivalence between Design A and B.
-- Expected result: 0 mismatches.

ATTACH DATABASE 'file:benchmark_a.db?mode=ro'
AS design_a;

WITH calculated_stock AS (
    SELECT
        batch_id,
        location_id,
        SUM(qty) AS on_hand_qty
    FROM design_a.stock_movement
    GROUP BY batch_id, location_id
),

-- Check for missing or incorrect summary records.
missing_or_incorrect AS (
    SELECT * FROM calculated_stock
    EXCEPT
    SELECT batch_id, location_id, on_hand_qty
    FROM main.stock_summary
),

-- Check for unexpected summary records.
unexpected AS (
    SELECT batch_id, location_id, on_hand_qty
    FROM main.stock_summary
    EXCEPT
    SELECT * FROM calculated_stock
)

SELECT
    (SELECT COUNT(*) FROM missing_or_incorrect)
        AS missing_or_incorrect,
    (SELECT COUNT(*) FROM unexpected)
        AS unexpected_records;

DETACH DATABASE design_a;