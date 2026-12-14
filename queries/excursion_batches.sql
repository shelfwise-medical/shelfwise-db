-- UC3: excursion_batches
SELECT
    h.hold_id,
    h.batch_id,
    b.product_id,
    p.name AS product_name,
    h.location_id,
    l.name AS location_name,
    h.from_ts,
    h.to_ts,
    h.outcome,
    h.reason
FROM quarantine_hold h
JOIN batch b ON h.batch_id = b.batch_id
JOIN product p ON b.product_id = p.product_id
JOIN location l ON h.location_id = l.location_id
ORDER BY h.from_ts, h.batch_id;
