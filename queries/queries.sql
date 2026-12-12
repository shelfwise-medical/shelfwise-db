-- ShelfWise Medical: Named Queries UC1 to UC7 (T-40)
-- Owner: Smit Vekariya (collected from query owners; all external inputs use bound :parameters)

-- ============================================================================
-- name: UC1_shortage_list
-- Owner: Smit Vekariya (T-14, T-29)
-- Actor: Inventory Planner (Leviscus)
-- Question: Which products have insufficient safe available stock for outstanding
--           customer orders, and how much more is needed?
-- Parameters: :as_of_date (defaults to '2026-03-16')
-- ============================================================================
WITH params AS (
    SELECT COALESCE(NULLIF(:as_of_date, ''), '2026-03-16') AS as_of_date
),
eligible_batch_location_stock AS (
    SELECT
        b.product_id,
        b.batch_id,
        sm.location_id,
        COALESCE(SUM(sm.qty), 0) AS location_on_hand_qty
    FROM batch AS b
    CROSS JOIN params AS p
    JOIN stock_movement AS sm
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
          FROM stock_movement AS sm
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
    LEFT JOIN (
        SELECT batch_id, SUM(location_on_hand_qty) AS batch_eligible_qty
        FROM eligible_batch_location_stock
        GROUP BY batch_id
    ) AS e
        ON e.batch_id = r.batch_id
    GROUP BY r.product_id
),
outstanding_demand AS (
    SELECT
        ol.product_id,
        COALESCE(SUM(
            ol.qty - COALESCE((
                SELECT SUM(a.qty)
                FROM allocation AS a
                WHERE a.order_id = ol.order_id
                  AND a.product_id = ol.product_id
                  AND co.status = 'allocated'
            ), 0)
        ), 0) AS outstanding_demand_qty
    FROM order_line AS ol
    JOIN customer_order AS co
        ON co.order_id = ol.order_id
    WHERE co.status IN ('created', 'allocated')
    GROUP BY ol.product_id
),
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

-- ============================================================================
-- name: UC2_fefo_pick_list
-- Owner: Anshpreet Singh (T-37)
-- Actor: Warehouse Picker (Anshpreet)
-- Question: Which batches, from which location, should be picked for this order
--           (first expiring, first out)?
-- Parameters: :order_id, :as_of_date (defaults to '2026-03-16')
-- ============================================================================
WITH params AS (
    SELECT CAST(:order_id AS INTEGER) AS order_id,
           COALESCE(NULLIF(:as_of_date, ''), '2026-03-16') AS as_of_date
),
demand AS (
    SELECT a.product_id, a.batch_id, a.qty AS need_qty
    FROM allocation AS a, params AS p
    WHERE a.order_id = p.order_id
    UNION ALL
    SELECT ol.product_id, NULL AS batch_id, ol.qty AS need_qty
    FROM order_line AS ol, params AS p
    WHERE ol.order_id = p.order_id
      AND NOT EXISTS (SELECT 1 FROM allocation AS a
                      WHERE a.order_id = p.order_id AND a.product_id = ol.product_id)
    UNION ALL
    SELECT ol.product_id, -1 AS batch_id,
           ol.qty - (SELECT COALESCE(SUM(a.qty), 0) FROM allocation AS a
                     WHERE a.order_id = p.order_id AND a.product_id = ol.product_id) AS need_qty
    FROM order_line AS ol, params AS p
    WHERE ol.order_id = p.order_id
      AND EXISTS (SELECT 1 FROM allocation AS a
                  WHERE a.order_id = p.order_id AND a.product_id = ol.product_id)
      AND ol.qty > (SELECT COALESCE(SUM(a.qty), 0) FROM allocation AS a
                    WHERE a.order_id = p.order_id AND a.product_id = ol.product_id)
),
other_reservations AS (
    SELECT a.batch_id, SUM(a.qty) AS reserved_qty
    FROM allocation AS a
    JOIN customer_order AS o ON o.order_id = a.order_id
    CROSS JOIN params AS p
    WHERE o.status = 'allocated'
      AND a.order_id <> p.order_id
    GROUP BY a.batch_id
),
room_stock AS (
    SELECT b.batch_id, b.product_id, b.lot_no, b.expiry_date,
           m.location_id, l.name AS room, SUM(m.qty) AS room_qty
    FROM stock_movement AS m
    JOIN batch AS b ON b.batch_id = m.batch_id
    JOIN location AS l ON l.location_id = m.location_id
    CROSS JOIN params AS p
    WHERE b.status = 'released'
      AND b.expiry_date > p.as_of_date
      AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h
                      WHERE h.batch_id = b.batch_id AND h.location_id = m.location_id
                        AND h.to_ts IS NULL)
    GROUP BY b.batch_id, b.product_id, b.lot_no, b.expiry_date, m.location_id, l.name
    HAVING SUM(m.qty) > 0
),
room_free AS (
    SELECT rs.*,
           MAX(0, rs.room_qty - MAX(0,
               COALESCE(r.reserved_qty, 0) - COALESCE(
                   SUM(rs.room_qty) OVER (
                       PARTITION BY rs.batch_id ORDER BY rs.location_id
                       ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0))) AS free_qty
    FROM room_stock AS rs
    LEFT JOIN other_reservations AS r ON r.batch_id = rs.batch_id
),
candidates AS (
    SELECT d.product_id, d.batch_id AS req_batch_id, d.need_qty,
           rf.batch_id, rf.lot_no, rf.expiry_date, rf.location_id, rf.room, rf.free_qty,
           COALESCE(SUM(rf.free_qty) OVER (
               PARTITION BY d.product_id, d.batch_id
               ORDER BY rf.expiry_date, rf.lot_no, rf.location_id
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS prior_qty
    FROM demand AS d
    JOIN room_free AS rf
      ON rf.product_id = d.product_id
     AND (d.batch_id IS NULL OR rf.batch_id = d.batch_id)
    WHERE rf.free_qty > 0
),
picks AS (
    SELECT 'PICK' AS line_type, p.order_id, c.product_id, pr.name AS product_name,
           c.batch_id, c.lot_no, c.expiry_date, c.location_id, c.room,
           MIN(c.free_qty, c.need_qty - c.prior_qty) AS pick_qty
    FROM candidates AS c
    JOIN product AS pr ON pr.product_id = c.product_id
    CROSS JOIN params AS p
    WHERE c.need_qty > c.prior_qty
),
shortages AS (
    SELECT 'SHORT' AS line_type, p.order_id, d.product_id, pr.name AS product_name,
           NULL AS batch_id, NULL AS lot_no, NULL AS expiry_date,
           NULL AS location_id, NULL AS room,
           d.need_qty - COALESCE((
               SELECT SUM(pick_qty) FROM picks AS pk
               WHERE pk.product_id = d.product_id
                 AND (pk.batch_id = d.batch_id OR d.batch_id IS NULL)), 0) AS pick_qty
    FROM demand AS d
    JOIN product AS pr ON pr.product_id = d.product_id
    CROSS JOIN params AS p
)
SELECT line_type, order_id, product_id, product_name,
       batch_id, lot_no, expiry_date, location_id, room, pick_qty
FROM (
    SELECT line_type, order_id, product_id, product_name,
           batch_id, lot_no, expiry_date, location_id, room, pick_qty, 0 AS ord
    FROM picks
    UNION ALL
    SELECT line_type, order_id, product_id, product_name,
           batch_id, lot_no, expiry_date, location_id, room, pick_qty, 1 AS ord
    FROM shortages
    WHERE pick_qty > 0
)
ORDER BY ord, product_id, expiry_date, lot_no, location_id;

-- ============================================================================
-- name: UC3_excursion_batches
-- Owner: Chengpu Li (T-38 draft, collected in T-40)
-- Actor: Quality Manager (Roberto)
-- Question: Which batches had stock in this cold room during this time window?
-- Parameters: :location_id, :from_ts, :to_ts
-- ============================================================================
WITH stock_before_window_end AS (
    SELECT
        sm.batch_id,
        sm.location_id,
        SUM(sm.qty) AS qty_at_window_end
    FROM stock_movement AS sm
    WHERE sm.location_id = CAST(:location_id AS INTEGER)
      AND sm.ts <= :to_ts
    GROUP BY sm.batch_id, sm.location_id
    HAVING SUM(sm.qty) > 0
),
moved_during_window AS (
    SELECT
        sm.batch_id,
        sm.location_id,
        SUM(CASE WHEN sm.qty > 0 THEN sm.qty ELSE 0 END) AS qty_in_during_window,
        SUM(CASE WHEN sm.qty < 0 THEN -sm.qty ELSE 0 END) AS qty_out_during_window
    FROM stock_movement AS sm
    WHERE sm.location_id = CAST(:location_id AS INTEGER)
      AND sm.ts >= :from_ts
      AND sm.ts <= :to_ts
    GROUP BY sm.batch_id, sm.location_id
)
SELECT
    b.batch_id,
    b.lot_no,
    p.product_id,
    p.name AS product_name,
    l.location_id,
    l.name AS location_name,
    b.expiry_date,
    b.status AS batch_status,
    COALESCE(sb.qty_at_window_end, 0) AS qty_in_room,
    COALESCE(mw.qty_in_during_window, 0) AS qty_received_in_window,
    COALESCE(mw.qty_out_during_window, 0) AS qty_picked_in_window,
    CASE
        WHEN EXISTS (
            SELECT 1
            FROM quarantine_hold AS qh
            WHERE qh.batch_id = b.batch_id
              AND qh.location_id = l.location_id
              AND qh.to_ts IS NULL
        ) THEN 1
        ELSE 0
    END AS has_open_hold
FROM batch AS b
JOIN product AS p ON p.product_id = b.product_id
JOIN location AS l ON l.location_id = CAST(:location_id AS INTEGER)
LEFT JOIN stock_before_window_end AS sb ON sb.batch_id = b.batch_id
LEFT JOIN moved_during_window AS mw ON mw.batch_id = b.batch_id
WHERE COALESCE(sb.qty_at_window_end, 0) > 0
   OR COALESCE(mw.qty_in_during_window, 0) > 0
   OR COALESCE(mw.qty_out_during_window, 0) > 0
ORDER BY b.batch_id ASC;

-- ============================================================================
-- name: UC4_recall_trace
-- Owner: Chengpu Li (T-38 draft, collected in T-40)
-- Actor: Quality Manager (Roberto)
-- Question: Which customers received units of this batch, when, and how many?
-- Parameters: :batch_id
-- ============================================================================
SELECT
    b.batch_id,
    b.lot_no,
    p.product_id,
    p.name AS product_name,
    c.customer_id,
    c.name AS customer_name,
    co.order_id,
    co.status AS order_status,
    a.qty AS allocated_qty,
    COALESCE(SUM(-sm.qty), 0) AS picked_qty,
    MIN(sm.ts) AS first_pick_ts,
    MAX(sm.ts) AS last_pick_ts
FROM allocation AS a
JOIN batch AS b ON b.batch_id = a.batch_id
JOIN product AS p ON p.product_id = b.product_id
JOIN customer_order AS co ON co.order_id = a.order_id
JOIN customer AS c ON c.customer_id = co.customer_id
LEFT JOIN stock_movement AS sm
    ON sm.batch_id = a.batch_id
   AND sm.kind = 'pick'
   AND sm.source_ref LIKE 'OPK-' || co.order_id || '-' || a.batch_id || '-%'
WHERE a.batch_id = CAST(:batch_id AS INTEGER)
  AND co.status IN ('allocated', 'picked', 'packed', 'shipped')
GROUP BY
    b.batch_id, b.lot_no, p.product_id, p.name,
    c.customer_id, c.name,
    co.order_id, co.status, a.qty
ORDER BY co.order_id ASC;

-- ============================================================================
-- name: UC5_expiring_soon
-- Owner: Smit Vekariya (T-40)
-- Actor: Inventory Planner (Leviscus)
-- Question: Which batches with stock left expire within the next N days?
-- Parameters: :as_of_date (defaults to '2026-03-16'), :days (defaults to 30)
-- ============================================================================
WITH params AS (
    SELECT
        COALESCE(NULLIF(:as_of_date, ''), '2026-03-16') AS as_of_date,
        COALESCE(CAST(NULLIF(:days, '') AS INTEGER), 30) AS horizon_days
)
SELECT
    b.batch_id,
    b.lot_no,
    p.product_id,
    p.name AS product_name,
    p.cold_chain,
    l.location_id,
    l.name AS location_name,
    b.expiry_date,
    CAST(julianday(b.expiry_date) - julianday(pr.as_of_date) AS INTEGER) AS days_until_expiry,
    SUM(sm.qty) AS on_hand_qty,
    CASE
        WHEN EXISTS (
            SELECT 1
            FROM quarantine_hold AS qh
            WHERE qh.batch_id = b.batch_id
              AND qh.location_id = sm.location_id
              AND qh.to_ts IS NULL
        ) THEN 1
        ELSE 0
    END AS is_held
FROM batch AS b
CROSS JOIN params AS pr
JOIN product AS p ON p.product_id = b.product_id
JOIN stock_movement AS sm ON sm.batch_id = b.batch_id
JOIN location AS l ON l.location_id = sm.location_id
WHERE b.status = 'released'
  AND b.expiry_date > pr.as_of_date
  AND b.expiry_date <= date(pr.as_of_date, '+' || pr.horizon_days || ' days')
GROUP BY
    b.batch_id, b.lot_no, p.product_id, p.name, p.cold_chain,
    l.location_id, l.name, b.expiry_date, pr.as_of_date
HAVING SUM(sm.qty) > 0
ORDER BY b.expiry_date ASC, b.batch_id ASC, l.location_id ASC;

-- ============================================================================
-- name: UC6_quarantine_queue
-- Owner: Chengpu Li / Ian Okach (collected in T-40)
-- Actor: Quality Manager (Roberto)
-- Question: Which batch/location pairs have an open hold, since when,
--           and how much stock is blocked?
-- Parameters: none
-- ============================================================================
SELECT
    qh.hold_id,
    b.batch_id,
    b.lot_no,
    p.product_id,
    p.name AS product_name,
    l.location_id,
    l.name AS location_name,
    COALESCE((
        SELECT SUM(sm.qty)
        FROM stock_movement AS sm
        WHERE sm.batch_id = qh.batch_id
          AND sm.location_id = qh.location_id
    ), 0) AS blocked_qty,
    qh.from_ts AS held_since,
    s.name AS opened_by,
    qh.reason
FROM quarantine_hold AS qh
JOIN batch AS b ON b.batch_id = qh.batch_id
JOIN product AS p ON p.product_id = b.product_id
JOIN location AS l ON l.location_id = qh.location_id
JOIN staff AS s ON s.staff_id = qh.opened_by
WHERE qh.to_ts IS NULL
ORDER BY qh.hold_id ASC;

-- ============================================================================
-- name: UC7_stock_by_location
-- Owner: Erick Liebisch / Ian Okach (collected in T-40)
-- Actor: Receiving Clerk (Erick), Inventory Planner (Leviscus)
-- Question: How much of this product is in each location, split by batch and status?
-- Parameters: :product_id
-- ============================================================================
SELECT
    p.product_id,
    p.name AS product_name,
    b.batch_id,
    b.lot_no,
    b.expiry_date,
    b.status AS batch_status,
    l.location_id,
    l.name AS location_name,
    SUM(sm.qty) AS on_hand_qty,
    CASE
        WHEN EXISTS (
            SELECT 1
            FROM quarantine_hold AS qh
            WHERE qh.batch_id = b.batch_id
              AND qh.location_id = sm.location_id
              AND qh.to_ts IS NULL
        ) THEN 'HELD'
        WHEN b.status = 'destroyed' THEN 'DESTROYED'
        ELSE 'AVAILABLE'
    END AS room_hold_state
FROM stock_movement AS sm
JOIN batch AS b ON b.batch_id = sm.batch_id
JOIN product AS p ON p.product_id = b.product_id
JOIN location AS l ON l.location_id = sm.location_id
WHERE b.product_id = CAST(:product_id AS INTEGER)
GROUP BY
    p.product_id, p.name, b.batch_id, b.lot_no, b.expiry_date,
    b.status, l.location_id, l.name
HAVING SUM(sm.qty) <> 0
ORDER BY b.expiry_date ASC, b.batch_id ASC, l.location_id ASC;
