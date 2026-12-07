-- T‑12 Excursion trigger: cold chain continuous temperature excursion
-- Assumptions:
-- 1. sensor_reading(location_id, ts, temp_c)
-- 2. location(location_id, is_cold_room)
-- 3. batch(batch_id, product_id)
-- 4. product(product_id, min_temp_c, max_temp_c, cold_chain)
-- 5. stock_movement(batch_id, location_id, qty, ts) signed qty
-- 6. quarantine_hold(hold_id, batch_id, location_id, from_ts, to_ts, reason, decided_by)

CREATE OR REPLACE FUNCTION detect_cold_excursion()
RETURNS TRIGGER AS $$
DECLARE
    v_window_start TIMESTAMPTZ;
    v_excursion_end TIMESTAMPTZ;
    v_loc_id INT := NEW.location_id;
BEGIN
    -- only run for cold rooms
    IF NOT EXISTS (SELECT 1 FROM location WHERE location_id = v_loc_id AND is_cold_room = 1) THEN
        RETURN NEW;
    END IF;

    -- Find continuous out-of-band run that just closed at NEW.ts
    -- Rule: >= 30 min continuous out of product band
    -- This simplified version uses the documented threshold; you can refine the gap logic if needed
    SELECT MIN(ts), MAX(ts)
    INTO v_window_start, v_excursion_end
    FROM sensor_reading s
    WHERE s.location_id = v_loc_id
      AND s.ts >= NEW.ts - INTERVAL '30 minutes'
      AND NOT EXISTS (
          SELECT 1
          FROM product p
          JOIN batch b ON b.product_id = p.product_id
          WHERE p.cold_chain = true
            AND s.temp_c BETWEEN p.min_temp_c AND p.max_temp_c
      );

    IF v_window_start IS NULL OR (v_excursion_end - v_window_start) < INTERVAL '30 minutes' THEN
        RETURN NEW;
    END IF;

    -- Insert quarantine_hold for every batch with positive on-hand quantity in this location at v_excursion_end
    INSERT INTO quarantine_hold (batch_id, location_id, from_ts, to_ts, reason, decided_by)
    SELECT DISTINCT sm.batch_id, v_loc_id, v_window_start, NULL,
        'Confirmed cold chain excursion, duration >= 30 min', 'system-trigger T-12'
    FROM (
        SELECT batch_id, SUM(qty) AS on_hand
        FROM stock_movement
        WHERE location_id = v_loc_id AND ts <= v_excursion_end
        GROUP BY batch_id
        HAVING SUM(qty) > 0
    ) sm
    -- avoid duplicate active hold on same (batch, location)
    WHERE NOT EXISTS (
        SELECT 1 FROM quarantine_hold qh
        WHERE qh.batch_id = sm.batch_id
          AND qh.location_id = v_loc_id
          AND qh.to_ts IS NULL
    );

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_sensor_excursion
AFTER INSERT ON sensor_reading
FOR EACH ROW
EXECUTE FUNCTION detect_cold_excursion();
