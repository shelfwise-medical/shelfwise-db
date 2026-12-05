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

-- 1. Net physical stock on hand per batch from the append-only movement trail,
--    filtered strictly to eligible (released and strictly unexpired) batches.
eligible_batch_stock AS (
    SELECT
        b.product_id,
        b.batch_id,
        COALESCE(SUM(sm.qty), 0) AS batch_on_hand_qty
    FROM batch AS b
    CROSS JOIN params AS p
    LEFT JOIN stock_movement AS sm
        ON sm.batch_id = b.batch_id
    WHERE b.status = 'released'
      AND b.expiry_date > p.as_of_date
    GROUP BY b.product_id, b.batch_id
),

eligible_product_stock AS (
    SELECT
        product_id,
        COALESCE(SUM(batch_on_hand_qty), 0) AS eligible_stock_qty
    FROM eligible_batch_stock
    GROUP BY product_id
),

-- 2. Active reservations on eligible batches for orders in 'allocated' status
--    (picked/packed orders are already deducted via stock_movement).
--    Joining batch with the same eligibility filter ensures quarantined/expired
--    batches are never double-counted against eligible stock.
active_allocations AS (
    SELECT
        a.product_id,
        COALESCE(SUM(a.qty), 0) AS allocated_qty
    FROM allocation AS a
    JOIN customer_order AS co
        ON co.order_id = a.order_id
    JOIN batch AS b
        ON b.batch_id = a.batch_id
    CROSS JOIN params AS p
    WHERE co.status = 'allocated'
      AND b.status = 'released'
      AND b.expiry_date > p.as_of_date
    GROUP BY a.product_id
),

-- 3. Unallocated demand from open orders still in 'created' status.
outstanding_demand AS (
    SELECT
        ol.product_id,
        COALESCE(SUM(ol.qty), 0) AS outstanding_demand_qty
    FROM order_line AS ol
    JOIN customer_order AS co
        ON co.order_id = ol.order_id
    WHERE co.status = 'created'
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
        COALESCE(od.outstanding_demand_qty, 0) AS outstanding_demand_qty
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
    (outstanding_demand_qty - safe_available_qty) AS shortage_qty
FROM product_stock_summary
WHERE outstanding_demand_qty > safe_available_qty
ORDER BY shortage_qty DESC, product_id ASC;