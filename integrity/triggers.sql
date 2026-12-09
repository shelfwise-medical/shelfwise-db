-- T-10: no negative stock (Decision: Option B in integrity/order-rules.md, section 3)
DROP TRIGGER IF EXISTS trg_no_negative_stock;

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