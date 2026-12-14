-- ShelfWise Medical: schema v2 (Sprint 2, T-05)
-- Owner: Erick Liebisch (data model)
-- Build:  sqlite3 shelfwise.db ".read schema/schema.sql"
--
-- v2 = v1 + the agreed rules of Sprint 2 (T-01 to T-04) + the remaining constraints.
-- Every change from v1 is listed in schema/notes.md and marked "v2:" below.
-- Dates are ISO-8601 TEXT: dates 'YYYY-MM-DD', times 'YYYY-MM-DDTHH:MM:SS'.
-- The CHECKs below reject any other format (v2).

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS quarantine_hold;
DROP TABLE IF EXISTS allocation;
DROP TABLE IF EXISTS order_line;
DROP TABLE IF EXISTS customer_order;
DROP TABLE IF EXISTS order_status_transition;
DROP TABLE IF EXISTS customer;
DROP TABLE IF EXISTS sensor_reading;
DROP TABLE IF EXISTS stock_movement;
DROP TABLE IF EXISTS batch;
DROP TABLE IF EXISTS location;
DROP TABLE IF EXISTS supplier;
DROP TABLE IF EXISTS product;
DROP TABLE IF EXISTS staff;

-- ── People: who did it ──────────────────────────────────────────────────

-- v2: new. Every "who" column points here, so a name is written only once.
-- staff_id 0 is the system itself (sensor trigger, imports): an automatic action
-- still has an author. Roles follow the actors in docs/charter.md.
CREATE TABLE staff (
    staff_id INTEGER PRIMARY KEY,
    name     TEXT    NOT NULL UNIQUE,
    role     TEXT    NOT NULL
             CHECK (role IN ('planner', 'quality', 'receiving', 'picker', 'system'))
) STRICT;

INSERT INTO staff (staff_id, name, role) VALUES (0, 'Sensor system', 'system');

-- ── Catalogue: what we sell and who delivers it ─────────────────────────

-- One row per product (not per box). Temperature limits belong to the product.
CREATE TABLE product (
    product_id  INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL UNIQUE,
    cold_chain  INTEGER NOT NULL CHECK (cold_chain IN (0, 1)),
    min_temp_c  REAL,                 -- NULL for ambient products
    max_temp_c  REAL,
    -- v2: a cold-chain product must have both limits, and the band must make sense.
    CHECK (cold_chain = 0 OR (min_temp_c IS NOT NULL AND max_temp_c IS NOT NULL)),
    CHECK (min_temp_c IS NULL OR max_temp_c IS NULL OR min_temp_c < max_temp_c)
) STRICT;

CREATE TABLE supplier (
    supplier_id INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL UNIQUE
) STRICT;

-- ── Warehouse: where the stock is and how much ──────────────────────────

-- A zone or a cold room.
CREATE TABLE location (
    location_id  INTEGER PRIMARY KEY,
    name         TEXT    NOT NULL UNIQUE,
    is_cold_room INTEGER NOT NULL CHECK (is_cold_room IN (0, 1))
) STRICT;

-- One delivery lot of a product. The expiry date belongs to the lot, not to the
-- product: two lots of the same insulin can expire on different days.
-- v2 (decision C, T-03): status keeps only facts about the WHOLE lot. Quarantine is
-- no longer a batch status, because one lot can be split between rooms and only
-- the part in the faulty room is blocked: see quarantine_hold.
CREATE TABLE batch (
    batch_id    INTEGER PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES product(product_id),
    supplier_id INTEGER NOT NULL REFERENCES supplier(supplier_id),
    lot_no      TEXT    NOT NULL,
    expiry_date TEXT    NOT NULL CHECK (expiry_date IS date(expiry_date, '+0 days')),   -- v2: 'YYYY-MM-DD'
    status      TEXT    NOT NULL DEFAULT 'released'
                CHECK (status IN ('released', 'destroyed')),               -- v2: 'quarantined' removed
    UNIQUE (product_id, lot_no),
    UNIQUE (batch_id, product_id)          -- target of allocation's (batch_id, product_id) key (T-39 review)
) STRICT;

-- Every stock change is a new row that is never edited (audit trail).
-- The location is stored here, not on batch, because one lot can be split
-- between rooms (e.g. 70 boxes stay in cold room 2, 30 are moved to cold room 1).
-- A move between rooms = two rows with the same batch: -30 in room 2, +30 in room 1.
-- Stock on hand of a batch in a location = SUM(qty) of its movements there.
CREATE TABLE stock_movement (
    movement_id INTEGER PRIMARY KEY,
    batch_id    INTEGER NOT NULL REFERENCES batch(batch_id),
    location_id INTEGER NOT NULL REFERENCES location(location_id),
    qty         INTEGER NOT NULL CHECK (qty <> 0),      -- + in, - out
    kind        TEXT    NOT NULL
                CHECK (kind IN ('receipt', 'pick', 'transfer', 'adjustment', 'destruction')),
    ts          TEXT    NOT NULL CHECK (ts IS strftime('%Y-%m-%dT%H:%M:%S', ts, '+0 seconds')),   -- v2: format
    source_ref  TEXT    NOT NULL UNIQUE,                 -- natural key: a re-sent delivery is absorbed by UPSERT
    created_by  INTEGER NOT NULL DEFAULT 0 REFERENCES staff(staff_id)        -- v2: who booked it (0 = system/import)
) STRICT;

-- ── Cold chain ──────────────────────────────────────────────────────────

-- The temperature is measured per cold room, not per box.
-- (location_id, ts) is the natural key: a re-sent reading is not stored twice.
CREATE TABLE sensor_reading (
    location_id INTEGER NOT NULL REFERENCES location(location_id),
    ts          TEXT    NOT NULL CHECK (ts IS strftime('%Y-%m-%dT%H:%M:%S', ts, '+0 seconds')),   -- v2: format
    temp_c      REAL    NOT NULL,
    PRIMARY KEY (location_id, ts)
) STRICT;

-- v2 (decision C, T-03): new. A quarantine blocks the stock of ONE batch in ONE location
-- from from_ts until to_ts. Open hold = to_ts IS NULL. Example: batch 511 is blocked
-- in cold room 2 while its boxes in cold room 1 stay available.
-- The excursion trigger (T-12) opens holds with opened_by = 0 (system); only a quality
-- manager may close one (enforced by trigger, T-04/T-13), as released or destroyed.
CREATE TABLE quarantine_hold (
    hold_id     INTEGER PRIMARY KEY,
    batch_id    INTEGER NOT NULL REFERENCES batch(batch_id),
    location_id INTEGER NOT NULL REFERENCES location(location_id),
    from_ts     TEXT    NOT NULL CHECK (from_ts IS strftime('%Y-%m-%dT%H:%M:%S', from_ts, '+0 seconds')),
    to_ts       TEXT             CHECK (to_ts IS NULL OR to_ts IS strftime('%Y-%m-%dT%H:%M:%S', to_ts, '+0 seconds')),
    reason      TEXT    NOT NULL,
    opened_by   INTEGER NOT NULL DEFAULT 0 REFERENCES staff(staff_id),
    closed_by   INTEGER          REFERENCES staff(staff_id),
    outcome     TEXT             CHECK (outcome IN ('released', 'destroyed')),
    CHECK (to_ts IS NULL OR to_ts > from_ts),
    -- an open hold has no closing data; a closed hold has all of it
    CHECK ((to_ts IS NULL AND closed_by IS NULL AND outcome IS NULL)
        OR (to_ts IS NOT NULL AND closed_by IS NOT NULL AND outcome IS NOT NULL))
) STRICT;

-- At most one OPEN hold per batch and location (a second excursion does not stack holds).
CREATE UNIQUE INDEX ux_hold_open ON quarantine_hold(batch_id, location_id) WHERE to_ts IS NULL;

-- ── Orders ──────────────────────────────────────────────────────────────

CREATE TABLE customer (
    customer_id INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL UNIQUE
) STRICT;

-- v2 (T-01, integrity/order-rules.md): new. The allowed status steps, as data.
-- Anshpreet's transition trigger (T-11) accepts a status change only if its pair is here.
CREATE TABLE order_status_transition (
    from_status TEXT NOT NULL,
    to_status   TEXT NOT NULL,
    PRIMARY KEY (from_status, to_status)
) STRICT;

INSERT INTO order_status_transition (from_status, to_status) VALUES
    ('created',   'allocated'),
    ('allocated', 'picked'),
    ('picked',    'packed'),
    ('packed',    'shipped'),
    ('created',   'cancelled'),
    ('allocated', 'cancelled'),
    ('picked',    'cancelled'),
    ('packed',    'cancelled');

-- Status values follow the lifecycle created → allocated → picked → packed → shipped.
CREATE TABLE customer_order (
    order_id          INTEGER PRIMARY KEY,
    customer_id       INTEGER NOT NULL REFERENCES customer(customer_id),
    status            TEXT    NOT NULL DEFAULT 'created'
                      CHECK (status IN ('created', 'allocated', 'picked', 'packed', 'shipped', 'cancelled')),
    created_at        TEXT    NOT NULL CHECK (created_at IS strftime('%Y-%m-%dT%H:%M:%S', created_at, '+0 seconds')),  -- v2: format
    -- v2 (order-rules.md section 5): status audit and cancellation
    status_changed_at TEXT    CHECK (status_changed_at IS NULL OR status_changed_at IS strftime('%Y-%m-%dT%H:%M:%S', status_changed_at, '+0 seconds')),
    cancelled_at      TEXT    CHECK (cancelled_at IS NULL OR cancelled_at IS strftime('%Y-%m-%dT%H:%M:%S', cancelled_at, '+0 seconds')),
    cancelled_by      INTEGER REFERENCES staff(staff_id),
    cancel_reason     TEXT,
    -- cancellation date exactly when the order is cancelled (both directions; T-06)
    CHECK (cancelled_at IS NULL OR status = 'cancelled'),
    CHECK (status <> 'cancelled' OR cancelled_at IS NOT NULL),
    CHECK (cancelled_at IS NOT NULL OR (cancelled_by IS NULL AND cancel_reason IS NULL))
) STRICT;

-- One product in an order: the bridge between orders and products (m:n).
CREATE TABLE order_line (
    order_id    INTEGER NOT NULL REFERENCES customer_order(order_id),
    product_id  INTEGER NOT NULL REFERENCES product(product_id),
    qty         INTEGER NOT NULL CHECK (qty > 0),
    PRIMARY KEY (order_id, product_id)
) STRICT;

-- Stock of one batch reserved for one order line (FEFO decides which batch).
-- One order line can be served from several batches.
CREATE TABLE allocation (
    order_id    INTEGER NOT NULL,
    product_id  INTEGER NOT NULL,
    batch_id    INTEGER NOT NULL REFERENCES batch(batch_id),
    qty         INTEGER NOT NULL CHECK (qty > 0),
    PRIMARY KEY (order_id, product_id, batch_id),
    FOREIGN KEY (order_id, product_id) REFERENCES order_line(order_id, product_id),
    FOREIGN KEY (batch_id, product_id) REFERENCES batch(batch_id, product_id)   -- the batch must be of the ordered product (T-39 review)
) STRICT;

-- ── Audit trail ─────────────────────────────────────────────────────────

-- v2 (T-04/T-13, Chengpu's PR #16 section 9.2): new. One row per change of a workflow
-- value (batch status, hold opened/closed, order cancelled), written by Chengpu's triggers.
-- Rows are only inserted, never edited. excursion_id from 9.2 is not a column: the
-- excursion is the quarantine_hold row (table_name = 'quarantine_hold', record_id = hold_id).
CREATE TABLE audit_log (
    audit_id   INTEGER PRIMARY KEY,
    table_name TEXT    NOT NULL CHECK (table_name IN ('batch', 'quarantine_hold', 'customer_order')),
    record_id  INTEGER NOT NULL,
    old_value  TEXT,                 -- NULL when the record is new (e.g. a hold is opened)
    new_value  TEXT    NOT NULL,
    actor_id   INTEGER NOT NULL REFERENCES staff(staff_id),
    change_ts  TEXT    NOT NULL CHECK (change_ts IS strftime('%Y-%m-%dT%H:%M:%S', change_ts, '+0 seconds')),
    reason     TEXT
) STRICT;

-- ── Indexes on foreign keys (SQLite does not create them automatically) ─
CREATE INDEX ix_batch_product         ON batch(product_id);
CREATE INDEX ix_movement_batch        ON stock_movement(batch_id);
CREATE INDEX ix_movement_location     ON stock_movement(location_id);
-- T-27: support the negative-stock trigger lookup on both key columns.
CREATE INDEX ix_movement_batch_location ON stock_movement(batch_id, location_id);
-- T-31: covering index so eligible-stock aggregation avoids stock_movement heap lookups.
CREATE INDEX ix_movement_batch_location_qty ON stock_movement(batch_id, location_id, qty);
CREATE INDEX ix_order_customer        ON customer_order(customer_id);
CREATE INDEX ix_order_line_product    ON order_line(product_id);
CREATE INDEX ix_allocation_batch      ON allocation(batch_id);
CREATE INDEX ix_hold_location         ON quarantine_hold(location_id);   -- v2
CREATE INDEX ix_audit_record          ON audit_log(table_name, record_id); -- v2

-- T-10: no negative stock (integrity/order-rules.md, section 3, option B)
CREATE TRIGGER trg_no_negative_stock
BEFORE INSERT ON stock_movement
WHEN NEW.qty < 0
 AND NOT EXISTS (SELECT 1 FROM stock_movement WHERE source_ref = NEW.source_ref)
BEGIN
  SELECT RAISE(ABORT, 'Negative stock: movement exceeds stock of this batch in this location')
  WHERE (SELECT COALESCE(SUM(qty), 0)
         FROM stock_movement
         WHERE batch_id = NEW.batch_id
           AND location_id = NEW.location_id) + NEW.qty < 0;
END;

-- T-11: only the order status steps listed in order_status_transition are allowed
-- (integrity/order-rules.md section 1). shipped and cancelled have no outgoing pair,
-- so an order can never leave them.
CREATE TRIGGER trg_order_status_transition
BEFORE UPDATE OF status ON customer_order
WHEN OLD.status <> NEW.status
BEGIN
  SELECT RAISE(ABORT, 'Invalid order status transition')
  WHERE NOT EXISTS (
    SELECT 1 FROM order_status_transition
    WHERE from_status = OLD.status AND to_status = NEW.status
  );
END;

-- T-30: atomic picking (decision A, integrity/order-rules.md section 7).
-- allocated → picked writes the pick movements of all the order's allocations in the
-- same statement as the status change: if one check or one movement fails, the status
-- stays 'allocated' and no movement is written (SQLite undoes the whole statement).
-- The pick time is status_changed_at; it is also the date for the expiry check
-- (same rule as the pick_list query: expiry_date <= pick date means expired).
CREATE TRIGGER trg_pick_order_check
BEFORE UPDATE OF status ON customer_order
WHEN OLD.status = 'allocated' AND NEW.status = 'picked'
BEGIN
  SELECT RAISE(ABORT, 'Picking needs status_changed_at (the pick time)')
  WHERE NEW.status_changed_at IS NULL;

  SELECT RAISE(ABORT, 'Order has no allocations to pick')
  WHERE NOT EXISTS (SELECT 1 FROM allocation WHERE order_id = NEW.order_id);

  -- T-29: every order line must be fully allocated (order-rules.md section 2). A line of
  -- 100 with 60 allocated cannot be picked as if it were complete.
  SELECT RAISE(ABORT, 'Order is not fully allocated: allocate every order line before picking')
  WHERE EXISTS (SELECT 1 FROM order_line AS ol
                WHERE ol.order_id = NEW.order_id
                  AND ol.qty <> (SELECT COALESCE(SUM(a.qty), 0) FROM allocation AS a
                                 WHERE a.order_id = ol.order_id AND a.product_id = ol.product_id));

  SELECT RAISE(ABORT, 'Cannot pick expired or destroyed stock')
  WHERE EXISTS (SELECT 1 FROM allocation AS a JOIN batch AS b ON b.batch_id = a.batch_id
                WHERE a.order_id = NEW.order_id
                  AND (b.status <> 'released' OR b.expiry_date <= date(NEW.status_changed_at)));

  -- Stock under an open hold does not count; if the rest is too little, say why.
  SELECT RAISE(ABORT, 'Cannot pick stock under active quarantine hold')
  WHERE EXISTS (
    SELECT 1 FROM allocation AS a
    WHERE a.order_id = NEW.order_id
      AND (SELECT COALESCE(SUM(m.qty), 0) FROM stock_movement AS m
           WHERE m.batch_id = a.batch_id
             AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h
                             WHERE h.batch_id = m.batch_id AND h.location_id = m.location_id
                               AND h.to_ts IS NULL)) < a.qty
      AND EXISTS (SELECT 1 FROM quarantine_hold AS h
                  WHERE h.batch_id = a.batch_id AND h.to_ts IS NULL));

  SELECT RAISE(ABORT, 'Not enough stock to pick this order')
  WHERE EXISTS (
    SELECT 1 FROM allocation AS a
    WHERE a.order_id = NEW.order_id
      AND (SELECT COALESCE(SUM(qty), 0) FROM stock_movement WHERE batch_id = a.batch_id) < a.qty);

  -- T-29: the same free stock as fefo_pick_list. Free = eligible stock of the batch (rooms
  -- without an open hold, more than zero) minus what OTHER allocated orders reserve on it,
  -- never below zero. Example: 30 eligible, 25 reserved by another order -> 5 free, so an
  -- allocation of 10 is refused (fefo_pick_list shows PICK 5 / SHORT 5 for it).
  SELECT RAISE(ABORT, 'Not enough stock to pick this order: other allocated orders reserve part of it')
  WHERE EXISTS (
    SELECT 1 FROM allocation AS a
    WHERE a.order_id = NEW.order_id
      AND COALESCE((SELECT SUM(room_qty) FROM
                      (SELECT SUM(m.qty) AS room_qty FROM stock_movement AS m
                       WHERE m.batch_id = a.batch_id
                         AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h
                                         WHERE h.batch_id = m.batch_id AND h.location_id = m.location_id
                                           AND h.to_ts IS NULL)
                       GROUP BY m.location_id
                       HAVING SUM(m.qty) > 0)), 0)
        - (SELECT COALESCE(SUM(r.qty), 0) FROM allocation AS r
           JOIN customer_order AS o ON o.order_id = r.order_id
           WHERE r.batch_id = a.batch_id AND o.status = 'allocated' AND r.order_id <> NEW.order_id)
        < a.qty);
END;

-- One 'pick' movement per allocation and room, rooms in location_id order, held rooms
-- skipped (as the generator's pick_for_order). source_ref follows the generator:
-- OPK-<order>-<batch>-<room>. created_by = 0: customer_order has no picker column yet.
-- T-29: the rooms are the ones fefo_pick_list shows. Stock reserved by other allocated
-- orders is taken from the batch's rooms in room order first, and this order picks from
-- what is left, so the movements match the pick list row for row.
CREATE TRIGGER trg_pick_order_movements
AFTER UPDATE OF status ON customer_order
WHEN OLD.status = 'allocated' AND NEW.status = 'picked'
BEGIN
  INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref, created_by)
  SELECT batch_id, location_id, -MIN(free_qty, need - taken_before), 'pick',
         NEW.status_changed_at,
         printf('OPK-%05d-%04d-%02d', NEW.order_id, batch_id, location_id), 0
  FROM (SELECT batch_id, location_id, need, free_qty,
               SUM(free_qty) OVER (PARTITION BY batch_id ORDER BY location_id) - free_qty AS taken_before
        FROM (SELECT batch_id, location_id, need,
                     MAX(0, MIN(on_hand,
                                SUM(on_hand) OVER (PARTITION BY batch_id ORDER BY location_id)
                                - reserved_qty)) AS free_qty
              FROM (SELECT a.batch_id, m.location_id, a.qty AS need, SUM(m.qty) AS on_hand,
                           (SELECT COALESCE(SUM(r.qty), 0) FROM allocation AS r
                            JOIN customer_order AS o ON o.order_id = r.order_id
                            WHERE r.batch_id = a.batch_id AND o.status = 'allocated'
                              AND r.order_id <> NEW.order_id) AS reserved_qty
                    FROM allocation AS a
                    JOIN stock_movement AS m ON m.batch_id = a.batch_id
                    WHERE a.order_id = NEW.order_id
                      AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h
                                      WHERE h.batch_id = m.batch_id AND h.location_id = m.location_id
                                        AND h.to_ts IS NULL)
                    GROUP BY a.batch_id, m.location_id
                    HAVING SUM(m.qty) > 0)))
  WHERE free_qty > 0 AND taken_before < need;
END;

-- T-36: cancelling a picked or packed order puts its stock back (order-rules.md section 1).
-- One compensating 'adjustment' row per pick movement of the order, same batch and room,
-- opposite qty, source_ref 'cancel:<pick source_ref>' (the ledger is never edited).
-- Same statement as the status change, so the order and its stock change together.
-- Cancelling an allocated order needs no row: only allocated orders reserve (decision A).
-- Stock that goes back into a held room stays blocked by the hold (trg_no_held_pick).
CREATE TRIGGER trg_cancel_restock
AFTER UPDATE OF status ON customer_order
WHEN NEW.status = 'cancelled' AND OLD.status IN ('picked', 'packed')
BEGIN
  INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref, created_by)
  SELECT batch_id, location_id, -qty, 'adjustment', NEW.cancelled_at,
         'cancel:' || source_ref, COALESCE(NEW.cancelled_by, 0)
  FROM stock_movement
  WHERE kind = 'pick' AND qty < 0
    AND source_ref LIKE printf('OPK-%05d-%%', NEW.order_id);
END;