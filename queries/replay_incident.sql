-- UC3: excursion_batches
-- Parameters: location_id (int), excursion_start (timestamptz), excursion_end (timestamptz)
CREATE OR REPLACE FUNCTION excursion_batches(
    p_location_id int,
    p_start timestamptz,
    p_end timestamptz
) RETURNS TABLE (
    batch_id int,
    product_id int,
    product_name text,
    min_temp_c numeric,
    max_temp_c numeric,
    hold_start timestamptz,
    hold_end timestamptz,
    reason text
) AS $$
SELECT DISTINCT
    b.batch_id,
    p.product_id,
    p.name AS product_name,
    p.min_temp_c,
    p.max_temp_c,
    qh.from_ts AS hold_start,
    qh.to_ts AS hold_end,
    qh.reason
FROM quarantine_hold qh
JOIN batch b ON qh.batch_id = b.batch_id
JOIN product p ON b.product_id = p.product_id
WHERE qh.location_id = p_location_id
  AND qh.from_ts < p_end
  AND qh.to_ts > p_start
ORDER BY b.batch_id;
$$ LANGUAGE sql STABLE;

-- UC4: recall_trace
-- Parameter: batch_id (int)
CREATE OR REPLACE FUNCTION recall_trace(p_batch_id int)
RETURNS TABLE (
    batch_id int,
    product_id int,
    product_name text,
    hold_id int,
    location_id int,
    is_cold_room boolean,
    from_ts timestamptz,
    to_ts timestamptz,
    reason text,
    decided_by text,
    quality_action text,
    action_ts timestamptz,
    pick_id int,
    pick_refused boolean
) AS $$
SELECT
    b.batch_id,
    p.product_id,
    p.name AS product_name,
    qh.hold_id,
    qh.location_id,
    loc.is_cold_room,
    qh.from_ts,
    qh.to_ts,
    qh.reason,
    qh.decided_by,
    qd.action AS quality_action,
    qd.action_ts,
    pk.pick_id,
    pk.refused AS pick_refused
FROM batch b
JOIN product p ON b.product_id = p.product_id
JOIN quarantine_hold qh ON b.batch_id = qh.batch_id
JOIN location loc ON qh.location_id = loc.location_id
LEFT JOIN quality_disposition qd ON qh.hold_id = qd.hold_id
LEFT JOIN pick pk ON b.batch_id = pk.batch_id
WHERE b.batch_id = p_batch_id
ORDER BY qh.from_ts;
$$ LANGUAGE sql STABLE;
