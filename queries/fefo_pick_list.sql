-- ShelfWise Medical: fefo_pick_list (UC2, T-37)
-- Owner: Anshpreet Singh (integrity & transactions)
-- Question: "For this order, which batches and rooms do I pick, and how many from each?"
--
-- Parameters (bound, never string-built):
--   :order_id    the order to pick
--   :as_of_date  'YYYY-MM-DD' reference date for the expiry check (defaults to '2026-03-16')
--
-- Rules (integrity/order-rules.md sections 2 and 7, decisions A, B and C):
--   * only released batches whose expiry_date is after :as_of_date (same rule as first-query.sql)
--   * never a room with an open quarantine hold for that batch
--   * FEFO: first expiring first; ties by lot_no, then room (location_id), so the list is stable
--   * stock reserved by OTHER allocated orders is not offered (it counts only up to the eligible
--     stock of its batch, the T-29 finding); this order's own allocations are not subtracted
--   * an allocated order is picked from its own allocated batches (what T-30 will book);
--     an order without allocations is picked from any eligible batch of the product
--   * if the eligible stock does not cover a line, one SHORT row says how much is missing
--   * T-29: a line allocated only in part (100 ordered, 60 allocated) is never shown as
--     complete: the part without an allocation is a SHORT row (40). The picking trigger
--     refuses such an order, so nothing is offered for it
-- Each row: PICK (take pick_qty from this lot in this room) or SHORT (pick_qty is missing).

WITH params AS (
    SELECT CAST(:order_id AS INTEGER) AS order_id,
           COALESCE(NULLIF(:as_of_date, ''), '2026-03-16') AS as_of_date
),

-- 1. What has to be picked: the order's allocations if it has any for that line, else the line.
demand AS (
    SELECT a.product_id, a.batch_id, a.qty AS need_qty
    FROM allocation AS a, params AS p
    WHERE a.order_id = p.order_id
    UNION ALL
    SELECT ol.product_id, NULL AS batch_id, ol.qty AS need_qty
    FROM order_line AS ol, params AS p
    WHERE ol.order_id = p.order_id
      AND NOT EXISTS (SELECT 1 FROM allocation AS a
                      WHERE a.order_id = ol.order_id AND a.product_id = ol.product_id)
),

-- 2. Eligible stock per batch and room: released, not expired, not held, more than zero.
room_stock AS (
    SELECT b.product_id, b.batch_id, b.lot_no, b.expiry_date, m.location_id,
           SUM(m.qty) AS on_hand_qty
    FROM batch AS b
    JOIN stock_movement AS m ON m.batch_id = b.batch_id
    CROSS JOIN params AS p
    WHERE b.status = 'released'
      AND b.expiry_date > p.as_of_date
      AND b.product_id IN (SELECT product_id FROM demand)
      AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h
                      WHERE h.batch_id = b.batch_id AND h.location_id = m.location_id
                        AND h.to_ts IS NULL)
    GROUP BY b.batch_id, m.location_id
    HAVING SUM(m.qty) > 0
),

-- 3. Reserved by other orders that are still 'allocated' (decision A), per batch.
reserved_by_others AS (
    SELECT a.batch_id, SUM(a.qty) AS reserved_qty
    FROM allocation AS a
    JOIN customer_order AS o ON o.order_id = a.order_id
    CROSS JOIN params AS p
    WHERE o.status = 'allocated' AND a.order_id <> p.order_id
    GROUP BY a.batch_id
),

-- 4. Free stock per room: the batch's reservation is taken from its rooms in room order,
--    and never more than the eligible stock (a reservation above it frees nothing).
room_free AS (
    SELECT rs.*,
           MAX(0, MIN(rs.on_hand_qty,
                      SUM(rs.on_hand_qty) OVER (PARTITION BY rs.batch_id ORDER BY rs.location_id)
                      - COALESCE(r.reserved_qty, 0))) AS free_qty
    FROM room_stock AS rs
    LEFT JOIN reserved_by_others AS r ON r.batch_id = rs.batch_id
),

-- 5. FEFO walk per demand row: running total of free stock, first expiring first.
walk AS (
    SELECT d.product_id, d.need_qty, d.batch_id AS demand_batch,
           f.batch_id, f.lot_no, f.expiry_date, f.location_id, f.free_qty,
           SUM(f.free_qty) OVER (PARTITION BY d.product_id, d.batch_id
                                 ORDER BY f.expiry_date, f.lot_no, f.location_id
                                 ROWS UNBOUNDED PRECEDING) - f.free_qty AS taken_before
    FROM demand AS d
    JOIN room_free AS f
      ON f.product_id = d.product_id
     AND (d.batch_id IS NULL OR f.batch_id = d.batch_id)
    WHERE f.free_qty > 0
),

picks AS (
    SELECT 'PICK' AS action, product_id, batch_id, lot_no, expiry_date, location_id,
           MIN(free_qty, need_qty - taken_before) AS pick_qty
    FROM walk
    WHERE taken_before < need_qty
),

-- 6. What the eligible stock cannot cover, plus (T-29) any part of a line of an allocated
--    order that has no allocation.
unallocated AS (
    SELECT 'SHORT' AS action, ol.product_id, NULL AS batch_id, NULL AS lot_no,
           NULL AS expiry_date, NULL AS location_id,
           ol.qty - SUM(a.qty) AS pick_qty
    FROM order_line AS ol
    JOIN allocation AS a ON a.order_id = ol.order_id AND a.product_id = ol.product_id
    CROSS JOIN params AS p
    WHERE ol.order_id = p.order_id
    GROUP BY ol.product_id, ol.qty
),

shorts AS (
    SELECT 'SHORT' AS action, d.product_id, d.batch_id, NULL AS lot_no, NULL AS expiry_date,
           NULL AS location_id,
           d.need_qty - COALESCE((SELECT SUM(MIN(w.free_qty, w.need_qty - w.taken_before))
                                  FROM walk AS w
                                  WHERE w.product_id = d.product_id
                                    AND w.demand_batch IS d.batch_id
                                    AND w.taken_before < w.need_qty), 0) AS pick_qty
    FROM demand AS d
)

SELECT x.action, x.product_id, pr.name AS product, x.lot_no, x.batch_id, x.expiry_date,
       l.name AS room, x.location_id, x.pick_qty
FROM (SELECT * FROM picks
      UNION ALL
      SELECT * FROM shorts WHERE pick_qty > 0
      UNION ALL
      SELECT * FROM unallocated WHERE pick_qty > 0) AS x
JOIN product AS pr ON pr.product_id = x.product_id
LEFT JOIN location AS l ON l.location_id = x.location_id
ORDER BY x.product_id, x.action = 'SHORT', x.expiry_date, x.lot_no, x.location_id;
