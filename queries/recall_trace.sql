-- UC4: recall_trace
SELECT
    h.hold_id,
    h.batch_id,
    b.lot_no,
    h.location_id,
    h.from_ts,
    h.to_ts,
    h.outcome,
    a.audit_id,
    a.table_name,
    a.record_id,
    a.old_value,
    a.new_value,
    a.actor_id,
    a.audit_at
FROM quarantine_hold h
JOIN batch b ON h.batch_id = b.batch_id
LEFT JOIN audit_log a
  ON a.table_name = 'quarantine_hold' AND a.record_id = h.hold_id
ORDER BY h.hold_id, a.audit_id;
