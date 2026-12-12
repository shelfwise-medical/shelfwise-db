-- T-12/T-13: SQLite implementation of Chengpu Li's PR #16 cold-chain design.
-- Install after schema/schema.sql and before loading sensor history.
-- Default generator remains a pre-quarantine baseline; T-28 owns normal ingestion activation.
-- Assumption: live readings arrive chronologically, every five minutes. The seeded
-- replay test sorts history; late/out-of-order live readings need a separate policy.
PRAGMA foreign_keys = ON;

CREATE TRIGGER IF NOT EXISTS trg_sensor_excursion
AFTER INSERT ON sensor_reading
WHEN EXISTS (SELECT 1 FROM location WHERE location_id = NEW.location_id AND is_cold_room = 1)
 AND EXISTS (SELECT 1 FROM product WHERE cold_chain = 1
             AND (NEW.temp_c < min_temp_c OR NEW.temp_c > max_temp_c))
BEGIN
    INSERT INTO quarantine_hold(batch_id, location_id, from_ts, reason, opened_by)
    SELECT b.batch_id, NEW.location_id,
           strftime('%Y-%m-%dT%H:%M:%S', NEW.ts, '-30 minutes'),
           'Confirmed 30-minute product-specific temperature excursion', 0
    FROM batch AS b
    JOIN product AS p ON p.product_id = b.product_id
    WHERE b.status = 'released' AND p.cold_chain = 1
      AND (NEW.temp_c < p.min_temp_c OR NEW.temp_c > p.max_temp_c)
      -- Exactly seven samples on the 5-minute grid, including both endpoints.
      -- An in-range sample or a missing grid sample prevents confirmation.
      AND 7 = (SELECT COUNT(*) FROM sensor_reading AS s
               WHERE s.location_id = NEW.location_id
                 AND s.ts BETWEEN strftime('%Y-%m-%dT%H:%M:%S', NEW.ts, '-30 minutes') AND NEW.ts
                 AND (unixepoch(NEW.ts) - unixepoch(s.ts)) % 300 = 0
                 AND (s.temp_c < p.min_temp_c OR s.temp_c > p.max_temp_c))
      AND NOT EXISTS (SELECT 1 FROM sensor_reading AS s
                      WHERE s.location_id = NEW.location_id
                        AND s.ts BETWEEN strftime('%Y-%m-%dT%H:%M:%S', NEW.ts, '-30 minutes') AND NEW.ts
                        AND s.temp_c BETWEEN p.min_temp_c AND p.max_temp_c)
      AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h
                      WHERE h.batch_id = b.batch_id AND h.location_id = NEW.location_id
                        AND h.to_ts IS NULL)
      AND (SELECT COALESCE(SUM(m.qty),0) FROM stock_movement AS m
           WHERE m.batch_id = b.batch_id AND m.location_id = NEW.location_id
             AND m.ts <= NEW.ts) > 0;
END;

-- Only an identified quality role may close a hold. SQLite does not authenticate
-- the caller: the application must bind closed_by to the authenticated actor.
CREATE TRIGGER IF NOT EXISTS trg_hold_authorized_close
BEFORE UPDATE OF to_ts ON quarantine_hold
WHEN OLD.to_ts IS NULL AND NEW.to_ts IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Only quality staff may close a quarantine hold')
    WHERE NOT EXISTS (SELECT 1 FROM staff WHERE staff_id = NEW.closed_by AND role = 'quality');
    SELECT RAISE(ABORT, 'A release assessment reason is required')
    WHERE NEW.reason IS NULL OR trim(NEW.reason) = '' OR NEW.reason = OLD.reason;
    -- Destruction must be represented in the movement ledger before closing the hold.
    SELECT RAISE(ABORT, 'Record destruction movements before closing hold')
    WHERE NEW.outcome = 'destroyed' AND (SELECT COALESCE(SUM(qty),0)
        FROM stock_movement WHERE batch_id = OLD.batch_id AND location_id = OLD.location_id) <> 0;
END;

CREATE TRIGGER IF NOT EXISTS trg_hold_open_audit
AFTER INSERT ON quarantine_hold
WHEN NEW.to_ts IS NULL
BEGIN
    INSERT INTO audit_log(table_name,record_id,old_value,new_value,actor_id,change_ts,reason)
    VALUES('quarantine_hold',NEW.hold_id,NULL,'open',NEW.opened_by,
           strftime('%Y-%m-%dT%H:%M:%S','now'),NEW.reason);
END;

CREATE TRIGGER IF NOT EXISTS trg_hold_close_audit
AFTER UPDATE OF to_ts ON quarantine_hold
WHEN OLD.to_ts IS NULL AND NEW.to_ts IS NOT NULL
BEGIN
    INSERT INTO audit_log(table_name,record_id,old_value,new_value,actor_id,change_ts,reason)
    VALUES('quarantine_hold',NEW.hold_id,'open',NEW.outcome,NEW.closed_by,
           strftime('%Y-%m-%dT%H:%M:%S','now'),NEW.reason);
END;

-- A new pick must not consume currently held stock. Seeded historical movements
-- load before sensor readings create holds; re-sent source_refs remain replay-safe.
CREATE TRIGGER IF NOT EXISTS trg_no_held_pick
BEFORE INSERT ON stock_movement
WHEN NEW.kind = 'pick' AND NEW.qty < 0
 AND NOT EXISTS (SELECT 1 FROM stock_movement WHERE source_ref = NEW.source_ref)
 AND EXISTS (SELECT 1 FROM quarantine_hold WHERE batch_id = NEW.batch_id
             AND location_id = NEW.location_id AND to_ts IS NULL)
BEGIN
    SELECT RAISE(ABORT, 'Cannot pick stock under active quarantine hold');
END;
