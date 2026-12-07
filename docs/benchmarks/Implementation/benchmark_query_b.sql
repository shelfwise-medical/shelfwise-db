-- database: ../../../benchmark_b.db
-- ShelfWise Medical
-- T-17: Design B shortage query

WITH params AS (
    SELECT COALESCE(
        :as_of_date, '2026-03-16'
    ) AS as_of_date
),

-- 1. Retrieve eligible stock from stock_summary.
eligible_batch_stock AS (
    SELECT
        b.product_id,
        b.batch_id,
        COALESCE(SUM(ss.on_hand_qty), 0)
            AS batch_on_hand_qty
    FROM batch AS b
    CROSS JOIN params AS p
    LEFT JOIN stock_summary AS ss
        ON ss.batch_id = b.batch_id
    WHERE b.status = 'released'
      AND b.expiry_date > p.as_of_date
    GROUP BY b.product_id, b.batch_id
),

-- Calculate total eligible stock per product.
eligible_product_stock AS (
    SELECT
        product_id,
        COALESCE(SUM(batch_on_hand_qty), 0)
            AS eligible_stock_qty
    FROM eligible_batch_stock
    GROUP BY product_id
),

-- 2. Calculate active reservations.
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

-- 3. Calculate outstanding customer demand.
outstanding_demand AS (
    SELECT
        ol.product_id,
        COALESCE(SUM(ol.qty), 0)
            AS outstanding_demand_qty
    FROM order_line AS ol
    JOIN customer_order AS co
        ON co.order_id = ol.order_id
    WHERE co.status = 'created'
    GROUP BY ol.product_id
),

-- 4. Calculate safe available stock.
product_stock_summary AS (
    SELECT
        pr.product_id,
        pr.name AS product_name,
        pr.cold_chain,
        COALESCE(eps.eligible_stock_qty, 0)
            AS eligible_stock_qty,
        COALESCE(aa.allocated_qty, 0)
            AS allocated_qty,
        COALESCE(eps.eligible_stock_qty, 0)
            - COALESCE(aa.allocated_qty, 0)
            AS safe_available_qty,
        COALESCE(od.outstanding_demand_qty, 0)
            AS outstanding_demand_qty
    FROM product AS pr
    LEFT JOIN eligible_product_stock AS eps
        ON eps.product_id = pr.product_id
    LEFT JOIN active_allocations AS aa
        ON aa.product_id = pr.product_id
    LEFT JOIN outstanding_demand AS od
        ON od.product_id = pr.product_id
)

-- 5. Return products with insufficient stock.
SELECT
    product_id,
    product_name,
    cold_chain,
    eligible_stock_qty,
    allocated_qty,
    safe_available_qty,
    outstanding_demand_qty,
    (outstanding_demand_qty - safe_available_qty)
        AS shortage_qty
FROM product_stock_summary
WHERE outstanding_demand_qty > safe_available_qty
ORDER BY shortage_qty DESC, product_id ASC;