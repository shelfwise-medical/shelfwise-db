-- ShelfWise Medical: constraint tests for schema v2 (T-06, Issue #28)
-- Owner: Erick Liebisch (data model)
-- Scope: the table constraints of schema/schema.sql. The triggers (T-10, T-11, T-12, T-13)
-- have their own tests in integrity/.
-- Run:   uv run python schema/run_tests.py      (writes schema/tests-output.txt)
--
-- How it works: run_tests.py builds a fresh in-memory database from schema/schema.sql,
-- loads the FIXTURE below (valid rows), then runs every TEST on its own and rolls it back.
-- EXPECT: OK      = the statement must be accepted
-- EXPECT: <text>  = the statement must be rejected with exactly this SQLite error
-- Every test changes ONE thing against a valid row, so the error comes from ONE constraint.
-- Coverage: every UNIQUE, CHECK and FOREIGN KEY in schema.sql has at least one test
-- (all 18 foreign keys individually), plus the composite primary key of allocation.
-- NOT NULL is shown once (staff.name) and STRICT once (product.min_temp_c), as examples
-- of rules SQLite applies the same way to every column.

-- FIXTURE
INSERT INTO staff (staff_id, name, role) VALUES (1, 'Lena Hoffmann', 'quality'), (2, 'Jonas Weber', 'planner');
INSERT INTO product VALUES (1, 'Insulin glargine pen', 1, 2.0, 8.0), (2, 'Paracetamol 500 mg', 0, NULL, NULL);
INSERT INTO supplier VALUES (1, 'Supplier A');
INSERT INTO location VALUES (1, 'Zone A', 0), (7, 'Cold room 2', 1);
INSERT INTO batch (batch_id, product_id, supplier_id, lot_no, expiry_date) VALUES (1, 1, 1, 'L-001', '2026-09-30'), (2, 2, 1, 'P-001', '2027-01-31');
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES (1, 7, 100, 'receipt', '2026-03-01T08:00:00', 'RCV-1');
INSERT INTO sensor_reading VALUES (7, '2026-03-14T03:05:00', 9.1);
INSERT INTO quarantine_hold (hold_id, batch_id, location_id, from_ts, reason) VALUES (1, 1, 7, '2026-03-14T03:35:00', 'excursion');
INSERT INTO customer VALUES (1, 'Pharmacy Nord');
INSERT INTO customer_order (order_id, customer_id, status, created_at) VALUES (1, 1, 'created', '2026-03-15T09:00:00');
INSERT INTO order_line VALUES (1, 1, 10);
-- END FIXTURE

-- ── staff ───────────────────────────────────────────────────────────────

-- TEST: staff accepts a valid person
-- EXPECT: OK
INSERT INTO staff (name, role) VALUES ('Receiving clerk 1', 'receiving');

-- TEST: staff.name is required
-- EXPECT: NOT NULL constraint failed: staff.name
INSERT INTO staff (name, role) VALUES (NULL, 'picker');

-- TEST: staff.name is unique (one name, one row)
-- EXPECT: UNIQUE constraint failed: staff.name
INSERT INTO staff (name, role) VALUES ('Lena Hoffmann', 'picker');

-- TEST: staff.role only allows the fixed roles
-- EXPECT: CHECK constraint failed: role IN ('planner', 'quality', 'receiving', 'picker', 'system')
INSERT INTO staff (name, role) VALUES ('Boss', 'jefe');

-- ── product ─────────────────────────────────────────────────────────────

-- TEST: product.name is unique
-- EXPECT: UNIQUE constraint failed: product.name
INSERT INTO product VALUES (3, 'Paracetamol 500 mg', 0, NULL, NULL);

-- TEST: product.cold_chain is 0 or 1
-- EXPECT: CHECK constraint failed: cold_chain IN (0, 1)
INSERT INTO product VALUES (3, 'Vaccine X', 2, 2.0, 8.0);

-- TEST: a cold-chain product needs both temperature limits
-- EXPECT: CHECK constraint failed: cold_chain = 0 OR (min_temp_c IS NOT NULL AND max_temp_c IS NOT NULL)
INSERT INTO product VALUES (3, 'Vaccine X', 1, 2.0, NULL);

-- TEST: min_temp_c must be below max_temp_c
-- EXPECT: CHECK constraint failed: min_temp_c IS NULL OR max_temp_c IS NULL OR min_temp_c < max_temp_c
INSERT INTO product VALUES (3, 'Vaccine X', 1, 8.0, 2.0);

-- TEST: STRICT rejects text in a REAL column
-- EXPECT: cannot store TEXT value in REAL column product.min_temp_c
INSERT INTO product VALUES (3, 'Vaccine X', 1, 'two', 8.0);

-- ── supplier, location ──────────────────────────────────────────────────

-- TEST: supplier.name is unique
-- EXPECT: UNIQUE constraint failed: supplier.name
INSERT INTO supplier VALUES (2, 'Supplier A');

-- TEST: location.is_cold_room is 0 or 1
-- EXPECT: CHECK constraint failed: is_cold_room IN (0, 1)
INSERT INTO location VALUES (9, 'Cold room 9', 5);

-- TEST: location.name is unique
-- EXPECT: UNIQUE constraint failed: location.name
INSERT INTO location VALUES (9, 'Zone A', 0);

-- TEST: customer.name is unique
-- EXPECT: UNIQUE constraint failed: customer.name
INSERT INTO customer VALUES (2, 'Pharmacy Nord');

-- ── batch ───────────────────────────────────────────────────────────────

-- TEST: batch accepts a valid ISO date
-- EXPECT: OK
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date) VALUES (1, 1, 'L-002', '2027-01-31');

-- TEST: batch.expiry_date rejects text that is not a date
-- EXPECT: CHECK constraint failed: expiry_date IS date(expiry_date, '+0 days')
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date) VALUES (1, 1, 'L-002', 'hola');

-- TEST: batch.expiry_date rejects the German format
-- EXPECT: CHECK constraint failed: expiry_date IS date(expiry_date, '+0 days')
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date) VALUES (1, 1, 'L-002', '30.09.2026');

-- TEST: batch.expiry_date rejects a day that does not exist
-- EXPECT: CHECK constraint failed: expiry_date IS date(expiry_date, '+0 days')
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date) VALUES (1, 1, 'L-002', '2026-02-30');

-- TEST: batch.status no longer allows 'quarantined' (decision C)
-- EXPECT: CHECK constraint failed: status IN ('released', 'destroyed')
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date, status) VALUES (1, 1, 'L-002', '2026-09-30', 'quarantined');

-- TEST: one lot number per product
-- EXPECT: UNIQUE constraint failed: batch.product_id, batch.lot_no
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date) VALUES (1, 1, 'L-001', '2026-09-30');

-- TEST: batch.product_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date) VALUES (99, 1, 'L-002', '2026-09-30');

-- TEST: batch.supplier_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO batch (product_id, supplier_id, lot_no, expiry_date) VALUES (1, 99, 'L-002', '2026-09-30');

-- ── stock_movement ──────────────────────────────────────────────────────

-- TEST: stock_movement.qty cannot be 0
-- EXPECT: CHECK constraint failed: qty <> 0
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES (1, 7, 0, 'pick', '2026-03-02T08:00:00', 'PCK-1');

-- TEST: stock_movement.kind only allows the known kinds
-- EXPECT: CHECK constraint failed: kind IN ('receipt', 'pick', 'transfer', 'adjustment', 'destruction')
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES (1, 7, -5, 'theft', '2026-03-02T08:00:00', 'PCK-1');

-- TEST: stock_movement.ts rejects a space instead of T
-- EXPECT: CHECK constraint failed: ts IS strftime('%Y-%m-%dT%H:%M:%S', ts, '+0 seconds')
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES (1, 7, -5, 'pick', '2026-03-02 08:00:00', 'PCK-1');

-- TEST: a re-sent delivery (same source_ref) is rejected by a plain INSERT
-- EXPECT: UNIQUE constraint failed: stock_movement.source_ref
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES (1, 7, 100, 'receipt', '2026-03-01T08:00:00', 'RCV-1');

-- TEST: stock_movement.created_by must be a known person
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref, created_by) VALUES (1, 7, -5, 'pick', '2026-03-02T08:00:00', 'PCK-1', 99);

-- TEST: stock_movement.batch_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES (99, 7, 10, 'receipt', '2026-03-02T08:00:00', 'RCV-2');

-- TEST: stock_movement.location_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES (1, 99, 10, 'receipt', '2026-03-02T08:00:00', 'RCV-2');

-- ── sensor_reading ──────────────────────────────────────────────────────

-- TEST: sensor_reading.ts rejects text that is not a time
-- EXPECT: CHECK constraint failed: ts IS strftime('%Y-%m-%dT%H:%M:%S', ts, '+0 seconds')
INSERT INTO sensor_reading VALUES (7, 'hola', 5.0);

-- TEST: one reading per room and time
-- EXPECT: UNIQUE constraint failed: sensor_reading.location_id, sensor_reading.ts
INSERT INTO sensor_reading VALUES (7, '2026-03-14T03:05:00', 9.1);

-- TEST: sensor_reading.location_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO sensor_reading VALUES (99, '2026-03-14T03:10:00', 5.0);

-- ── quarantine_hold ─────────────────────────────────────────────────────

-- TEST: a closed hold with all closing data is accepted
-- EXPECT: OK
UPDATE quarantine_hold SET to_ts = '2026-03-15T10:00:00', closed_by = 1, outcome = 'released' WHERE hold_id = 1;

-- TEST: quarantine_hold.from_ts rejects text that is not a time
-- EXPECT: CHECK constraint failed: from_ts IS strftime('%Y-%m-%dT%H:%M:%S', from_ts, '+0 seconds')
INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) VALUES (1, 1, 'hola', 'excursion');

-- TEST: quarantine_hold.to_ts rejects 'zzz' (it would pass the to_ts > from_ts check)
-- EXPECT: CHECK constraint failed: to_ts IS NULL OR to_ts IS strftime('%Y-%m-%dT%H:%M:%S', to_ts, '+0 seconds')
UPDATE quarantine_hold SET to_ts = 'zzz', closed_by = 1, outcome = 'released' WHERE hold_id = 1;

-- TEST: a hold cannot end before it starts
-- EXPECT: CHECK constraint failed: to_ts IS NULL OR to_ts > from_ts
UPDATE quarantine_hold SET to_ts = '2026-03-13T10:00:00', closed_by = 1, outcome = 'released' WHERE hold_id = 1;

-- TEST: a closed hold needs who closed it (all or nothing)
-- EXPECT: CHECK constraint failed: (to_ts IS NULL AND closed_by IS NULL AND outcome IS NULL)
        OR (to_ts IS NOT NULL AND closed_by IS NOT NULL AND outcome IS NOT NULL)
UPDATE quarantine_hold SET to_ts = '2026-03-15T10:00:00', outcome = 'released' WHERE hold_id = 1;

-- TEST: quarantine_hold.outcome only allows released or destroyed
-- EXPECT: CHECK constraint failed: outcome IN ('released', 'destroyed')
UPDATE quarantine_hold SET to_ts = '2026-03-15T10:00:00', closed_by = 1, outcome = 'sold' WHERE hold_id = 1;

-- TEST: only one OPEN hold per batch and room
-- EXPECT: UNIQUE constraint failed: quarantine_hold.batch_id, quarantine_hold.location_id
INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) VALUES (1, 7, '2026-03-14T03:40:00', 'excursion');

-- TEST: quarantine_hold.batch_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) VALUES (99, 7, '2026-03-14T03:35:00', 'excursion');

-- TEST: quarantine_hold.closed_by must be a known person
-- EXPECT: FOREIGN KEY constraint failed
UPDATE quarantine_hold SET to_ts = '2026-03-15T10:00:00', closed_by = 99, outcome = 'released' WHERE hold_id = 1;

-- TEST: quarantine_hold.location_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) VALUES (1, 99, '2026-03-14T03:35:00', 'excursion');

-- TEST: quarantine_hold.opened_by must be a known person
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason, opened_by) VALUES (1, 1, '2026-03-14T03:35:00', 'excursion', 99);

-- ── customer_order ──────────────────────────────────────────────────────

-- TEST: a cancelled order with date, person and reason is accepted
-- EXPECT: OK
UPDATE customer_order SET status = 'cancelled', cancelled_at = '2026-03-15T12:00:00', cancelled_by = 2, cancel_reason = 'customer request' WHERE order_id = 1;

-- TEST: customer_order.status only allows the lifecycle states
-- EXPECT: CHECK constraint failed: status IN ('created', 'allocated', 'picked', 'packed', 'shipped', 'cancelled')
INSERT INTO customer_order (customer_id, status, created_at) VALUES (1, 'lost', '2026-03-15T09:30:00');

-- TEST: customer_order.created_at rejects text that is not a time
-- EXPECT: CHECK constraint failed: created_at IS strftime('%Y-%m-%dT%H:%M:%S', created_at, '+0 seconds')
INSERT INTO customer_order (customer_id, created_at) VALUES (1, 'hola');

-- TEST: customer_order.cancelled_at rejects text that is not a time
-- EXPECT: CHECK constraint failed: cancelled_at IS NULL OR cancelled_at IS strftime('%Y-%m-%dT%H:%M:%S', cancelled_at, '+0 seconds')
UPDATE customer_order SET status = 'cancelled', cancelled_at = 'hola' WHERE order_id = 1;

-- TEST: a cancelled order must have a cancellation date (tightened in T-06)
-- EXPECT: CHECK constraint failed: status <> 'cancelled' OR cancelled_at IS NOT NULL
UPDATE customer_order SET status = 'cancelled' WHERE order_id = 1;

-- TEST: only a cancelled order can have a cancellation date
-- EXPECT: CHECK constraint failed: cancelled_at IS NULL OR status = 'cancelled'
UPDATE customer_order SET cancelled_at = '2026-03-15T12:00:00' WHERE order_id = 1;

-- TEST: who/why only together with a cancellation date
-- EXPECT: CHECK constraint failed: cancelled_at IS NOT NULL OR (cancelled_by IS NULL AND cancel_reason IS NULL)
UPDATE customer_order SET cancel_reason = 'no reason' WHERE order_id = 1;

-- TEST: an ordinary order keeps its optional dates empty (NULL is still valid)
-- EXPECT: OK
INSERT INTO customer_order (customer_id, status, created_at, status_changed_at, cancelled_at) VALUES (1, 'allocated', '2026-03-15T09:30:00', NULL, NULL);

-- TEST: customer_order.status_changed_at rejects text that is not a time
-- EXPECT: CHECK constraint failed: status_changed_at IS NULL OR status_changed_at IS strftime('%Y-%m-%dT%H:%M:%S', status_changed_at, '+0 seconds')
UPDATE customer_order SET status_changed_at = 'hola' WHERE order_id = 1;

-- TEST: customer_order.customer_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO customer_order (customer_id, created_at) VALUES (99, '2026-03-15T09:30:00');

-- TEST: customer_order.cancelled_by must be a known person
-- EXPECT: FOREIGN KEY constraint failed
UPDATE customer_order SET status = 'cancelled', cancelled_at = '2026-03-15T12:00:00', cancelled_by = 99 WHERE order_id = 1;

-- ── order_line, allocation, order_status_transition ─────────────────────

-- TEST: order_line.qty must be positive
-- EXPECT: CHECK constraint failed: qty > 0
INSERT INTO order_line VALUES (1, 2, -3);

-- TEST: one line per product in an order
-- EXPECT: UNIQUE constraint failed: order_line.order_id, order_line.product_id
INSERT INTO order_line VALUES (1, 1, 5);

-- TEST: an allocation must belong to an existing order line (order 99 does not exist;
-- batch 1 is product 1, so only the order-line key can fail)
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO allocation VALUES (99, 1, 1, 5);

-- TEST: allocation.qty must be positive
-- EXPECT: CHECK constraint failed: qty > 0
INSERT INTO allocation VALUES (1, 1, 1, 0);

-- TEST: each allowed status step is listed once
-- EXPECT: UNIQUE constraint failed: order_status_transition.from_status, order_status_transition.to_status
INSERT INTO order_status_transition VALUES ('created', 'allocated');

-- TEST: order_line.order_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO order_line VALUES (99, 1, 5);

-- TEST: allocation.batch_id must exist
-- Note: a batch that does not exist also breaks the (batch_id, product_id) key to batch,
-- so this test cannot isolate one foreign key; the paracetamol test below isolates the second one.
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO allocation VALUES (1, 1, 99, 5);

-- TEST: order_line.product_id must exist
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO order_line VALUES (1, 99, 5);

-- TEST: the same batch is allocated only once to the same order line (composite primary key)
-- EXPECT: UNIQUE constraint failed: allocation.order_id, allocation.product_id, allocation.batch_id
INSERT INTO allocation VALUES (1, 1, 1, 5), (1, 1, 1, 3);

-- TEST: the allocated batch must be of the ordered product (insulin line, paracetamol batch)
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO allocation VALUES (1, 1, 2, 5);

-- ── audit_log ───────────────────────────────────────────────────────────

-- TEST: audit_log accepts a hold opened by the system
-- EXPECT: OK
INSERT INTO audit_log (table_name, record_id, old_value, new_value, actor_id, change_ts, reason) VALUES ('quarantine_hold', 1, NULL, 'open', 0, '2026-03-14T03:35:00', 'excursion');

-- TEST: audit_log.table_name only allows the audited tables
-- EXPECT: CHECK constraint failed: table_name IN ('batch', 'quarantine_hold', 'customer_order')
INSERT INTO audit_log (table_name, record_id, new_value, actor_id, change_ts) VALUES ('product', 1, 'x', 0, '2026-03-14T03:35:00');

-- TEST: audit_log.change_ts rejects text that is not a time
-- EXPECT: CHECK constraint failed: change_ts IS strftime('%Y-%m-%dT%H:%M:%S', change_ts, '+0 seconds')
INSERT INTO audit_log (table_name, record_id, new_value, actor_id, change_ts) VALUES ('batch', 1, 'destroyed', 1, 'hola');

-- TEST: audit_log.actor_id must be a known person
-- EXPECT: FOREIGN KEY constraint failed
INSERT INTO audit_log (table_name, record_id, new_value, actor_id, change_ts) VALUES ('batch', 1, 'destroyed', 99, '2026-03-15T10:00:00');
