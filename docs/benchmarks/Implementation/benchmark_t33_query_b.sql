-- T-33: Design B; same T-29 decision as Design A, using stored physical balances.
-- ShelfWise Medical: First Query (Sprint 2, T-14 / Issue #12)
-- Owner: Smit Vekariya (Queries & indexes)
-- Question: "Which products have insufficient safe available stock to fulfil
--            outstanding customer orders, and how much more is needed?"
--
-- Reference date parameter: :as_of_date (ISO-8601 'YYYY-MM-DD', defaults to '2026-03-16'
-- to match the seeded generator snapshot in generator/README.md)
-- Definitions & worked example: see queries/definitions.md

WITH params AS (
    SELECT COALESCE(:as_of_date, '2026-03-16') AS as_of_date
),

-- 1. Net physical stock on hand per (batch, location) from the append-only movement trail,
--    filtered strictly to eligible batches (status = 'released', expiry_date > :as_of_date,
--    Decision B) and locations without an active room-level hold in quarantine_hold
--    (to_ts IS NULL, Decision C).
eligible_batch_location_stock AS (
    SELECT
        b.product_id,
        b.batch_id,
        sm.location_id,
        COALESCE(SUM(sm.on_hand_qty), 0) AS location_on_hand_qty
    FROM batch AS b
    CROSS JOIN params AS p
    JOIN stock_summary AS sm
        ON sm.batch_id = b.batch_id
    WHERE b.status = 'released'
      AND b.expiry_date > p.as_of_date
      AND NOT EXISTS (
          SELECT 1
          FROM quarantine_hold AS qh
          WHERE qh.batch_id = b.batch_id
            AND qh.location_id = sm.location_id
            AND qh.to_ts IS NULL
      )
    GROUP BY b.product_id, b.batch_id, sm.location_id
),

eligible_product_stock AS (
    SELECT
        product_id,
        COALESCE(SUM(location_on_hand_qty), 0) AS eligible_stock_qty
    FROM eligible_batch_location_stock
    GROUP BY product_id
),

-- 2. Active reservations on eligible stock for orders in 'allocated' status
--    (picked/packed orders are already deducted via stock_movement, Decision A).
--    Requiring an eligible (unquarantined) location on the batch ensures stock
--    blocked by a room-level hold is never double-counted against remaining stock.
--    T-29: per batch, a reservation counts only up to the eligible stock of that batch
--    (rooms without an open hold); the rest is unsafe_reserved_qty and is reported as
--    shortage. Example (decision record, 7 Dec): 50 reserved on a batch with 30 eligible ->
--    30 counted, safe available 0 (not -20), 20 unsafe. The shortage number is the same as
--    before (demand + reserved - eligible); only safe available can no longer go negative.
--    Open (T-29): a batch whose rooms are all held still drops out here (EXISTS below).
reserved_by_batch AS (
    SELECT
        a.product_id,
        a.batch_id,
        SUM(a.qty) AS reserved_qty
    FROM allocation AS a
    JOIN customer_order AS co
        ON co.order_id = a.order_id
    JOIN batch AS b
        ON b.batch_id = a.batch_id
    CROSS JOIN params AS p
    WHERE co.status = 'allocated'
      AND b.status = 'released'
      AND b.expiry_date > p.as_of_date
      AND EXISTS (
          SELECT 1
          FROM stock_summary AS sm
          WHERE sm.batch_id = b.batch_id
            AND NOT EXISTS (
                SELECT 1
                FROM quarantine_hold AS qh
                WHERE qh.batch_id = b.batch_id
                  AND qh.location_id = sm.location_id
                  AND qh.to_ts IS NULL
            )
      )
    GROUP BY a.product_id, a.batch_id
),

active_allocations AS (
    SELECT
        r.product_id,
        SUM(MIN(r.reserved_qty, MAX(0, COALESCE(e.batch_eligible_qty, 0)))) AS allocated_qty,
        SUM(r.reserved_qty - MIN(r.reserved_qty, MAX(0, COALESCE(e.batch_eligible_qty, 0)))) AS unsafe_reserved_qty
    FROM reserved_by_batch AS r
    LEFT JOIN (SELECT batch_id, SUM(location_on_hand_qty) AS batch_eligible_qty
               FROM eligible_batch_location_stock
               GROUP BY batch_id) AS e
        ON e.batch_id = r.batch_id
    GROUP BY r.product_id
),

-- 3. Unallocated demand: every line of an order still in 'created' status, plus (T-29) the
--    part of a line of an 'allocated' order that has no allocation (100 ordered, 60
--    allocated -> 40 still outstanding). Same rule as fefo_pick_list and the picking trigger.
outstanding_demand AS (
    SELECT
        ol.product_id,
        COALESCE(SUM(ol.qty - COALESCE((SELECT SUM(a.qty) FROM allocation AS a
                                        WHERE a.order_id = ol.order_id
                                          AND a.product_id = ol.product_id
                                          AND co.status = 'allocated'), 0)), 0) AS outstanding_demand_qty
    FROM order_line AS ol
    JOIN customer_order AS co
        ON co.order_id = ol.order_id
    WHERE co.status IN ('created', 'allocated')
    GROUP BY ol.product_id
),

-- 4. Combine per product to compute safe available stock and net shortage.
product_stock_summary AS (
    SELECT
        pr.product_id,
        pr.name AS product_name,
        pr.cold_chain,
        COALESCE(eps.eligible_stock_qty, 0) AS eligible_stock_qty,
        COALESCE(aa.allocated_qty, 0) AS allocated_qty,
        COALESCE(eps.eligible_stock_qty, 0) - COALESCE(aa.allocated_qty, 0) AS safe_available_qty,
        COALESCE(od.outstanding_demand_qty, 0) AS outstanding_demand_qty,
        COALESCE(aa.unsafe_reserved_qty, 0) AS unsafe_reserved_qty
    FROM product AS pr
    LEFT JOIN eligible_product_stock AS eps
        ON eps.product_id = pr.product_id
    LEFT JOIN active_allocations AS aa
        ON aa.product_id = pr.product_id
    LEFT JOIN outstanding_demand AS od
        ON od.product_id = pr.product_id
)

SELECT
    product_id,
    product_name,
    cold_chain,
    eligible_stock_qty,
    allocated_qty,
    safe_available_qty,
    outstanding_demand_qty,
    unsafe_reserved_qty,
    (outstanding_demand_qty + unsafe_reserved_qty - safe_available_qty) AS shortage_qty
FROM product_stock_summary
WHERE outstanding_demand_qty + unsafe_reserved_qty > safe_available_qty
ORDER BY shortage_qty DESC, product_id ASC;