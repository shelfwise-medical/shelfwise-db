"""T-06/T-10 focused regressions; no on-disk database is changed.
Run from repo root: uv run python integrity/test_integrity_corrections.py
"""
from pathlib import Path
from contextlib import closing
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = (ROOT / 'schema/schema.sql').read_text(encoding='utf-8-sig')
GOOD_DATE = '2024-02-29'
GOOD_TS = '2024-02-29T12:34:56'
BAD_DATES = ('not-a-date', '2026-02-29', '2026-02-30', '2026-2-03', '2026-03-16T00:00:00')
BAD_TIMES = ('not-a-time', '2026-02-29T12:00:00', '2026-02-30T12:00:00',
             '2026-03-16T24:00:00', '2026-03-16T12:60:00', '2026-03-16 12:00:00',
             '2026-03-16T12:00:00Z', '2026-03-16T12:00:00.123')
results = []

def check(label, ok, detail=''):
    results.append(bool(ok))
    print(f'{"PASS" if ok else "FAIL"} | {label}' + (f' | {detail}' if detail else ''))

def fixture():
    c = sqlite3.connect(':memory:', isolation_level=None)
    c.executescript(SCHEMA)
    c.executescript("""
    INSERT INTO product VALUES(1,'Chilled',1,2,8);
    INSERT INTO supplier VALUES(1,'Supplier');
    INSERT INTO location VALUES(1,'Cold room',1);
    INSERT INTO batch(batch_id,product_id,supplier_id,lot_no,expiry_date) VALUES(1,1,1,'L1','2026-09-30');
    INSERT INTO customer VALUES(1,'Customer');
    INSERT INTO stock_movement(batch_id,location_id,qty,kind,ts,source_ref)
      VALUES(1,1,10,'receipt','2024-02-28T00:00:00','receipt');
    """)
    return c

def insert(c, label, sql, params, reject=None):
    c.execute('SAVEPOINT test_case')
    try:
        try:
            c.execute(sql, params)
        except sqlite3.IntegrityError as e:
            check(label, reject is not None and reject in str(e), str(e))
        else:
            check(label, reject is None, 'accepted')
    finally:
        c.execute('ROLLBACK TO test_case')
        c.execute('RELEASE test_case')

# Each case supplies an otherwise valid row, so a failed INSERT isolates the
# relevant date/time constraint (including nullable fields and valid leap day).
cases = [
 ('batch.expiry_date', False, GOOD_DATE, BAD_DATES,
  "INSERT INTO batch(batch_id,product_id,supplier_id,lot_no,expiry_date) VALUES(2,1,1,'L2',?)", lambda x: (x,)),
 ('stock_movement.ts', False, GOOD_TS, BAD_TIMES,
  "INSERT INTO stock_movement(batch_id,location_id,qty,kind,ts,source_ref) VALUES(1,1,1,'receipt',?,'test')", lambda x: (x,)),
 ('sensor_reading.ts', False, GOOD_TS, BAD_TIMES,
  'INSERT INTO sensor_reading VALUES(1,?,5)', lambda x: (x,)),
 ('quarantine_hold.from_ts', False, GOOD_TS, BAD_TIMES,
  "INSERT INTO quarantine_hold(batch_id,location_id,from_ts,reason) VALUES(1,1,?,'test')", lambda x: (x,)),
 ('quarantine_hold.to_ts', True, GOOD_TS, BAD_TIMES,
  "INSERT INTO quarantine_hold(batch_id,location_id,from_ts,to_ts,reason,closed_by,outcome) VALUES(1,1,'2024-02-28T00:00:00',?,'test',?,?)", lambda x: (x, None if x is None else 0, None if x is None else 'released')),
 ('customer_order.created_at', False, GOOD_TS, BAD_TIMES,
  "INSERT INTO customer_order(order_id,customer_id,created_at) VALUES(1,1,?)", lambda x: (x,)),
 ('customer_order.status_changed_at', True, GOOD_TS, BAD_TIMES,
  "INSERT INTO customer_order(order_id,customer_id,created_at,status_changed_at) VALUES(1,1,'2024-02-28T00:00:00',?)", lambda x: (x,)),
 ('customer_order.cancelled_at', True, GOOD_TS, BAD_TIMES,
  # T-06: a cancelled order must have cancelled_at, so the NULL case uses a 'created' order
  "INSERT INTO customer_order(order_id,customer_id,status,created_at,cancelled_at) VALUES(1,1,?,'2024-02-28T00:00:00',?)", lambda x: ('created' if x is None else 'cancelled', x)),
 ('audit_log.change_ts', False, GOOD_TS, BAD_TIMES,
  "INSERT INTO audit_log(table_name,record_id,new_value,actor_id,change_ts) VALUES('batch',1,'released',0,?)", lambda x: (x,)),
]
print('SQLite', sqlite3.sqlite_version)
with closing(fixture()) as c:
    for name, nullable, good, bad, sql, params in cases:
        insert(c, f'{name}: valid leap-day value', sql, params(good))
        insert(c, f'{name}: NULL', sql, params(None), None if nullable else 'NOT NULL constraint failed')
        for value in bad:
            # Require the date CHECK itself, not another unrelated constraint.
            col = name.split('.')[-1]
            insert(c, f'{name}: {value!r} rejected', sql, params(value),
                   f'CHECK constraint failed: {col} IS')
    check('date fixture foreign keys intact', c.execute('PRAGMA foreign_key_check').fetchall() == [])

# T-27: there is only one supported trigger definition. The 100-check
# PR #57 receipt remains historical evidence of the former two variants.
for variant in ('schema',):
    with closing(fixture()) as c:
        sql = "INSERT INTO stock_movement(batch_id,location_id,qty,kind,ts,source_ref) VALUES(1,1,?,'pick','2024-02-29T12:34:56',?)"
        insert(c, f'{variant}: oversized pick rejected', sql, (-11,'oversize'), 'Negative stock: movement exceeds stock of this batch in this location')
        c.execute(sql, (-10,'exact'))
        def state():
            return c.execute('SELECT COUNT(*), SUM(qty) FROM stock_movement WHERE batch_id=1 AND location_id=1').fetchone()
        check(f'{variant}: exact pick leaves zero', state() == (2,0), repr(state()))
        try:
            c.execute(sql + ' ON CONFLICT(source_ref) DO NOTHING', (-10,'exact'))
        except sqlite3.IntegrityError as e:
            check(f'{variant}: duplicate replay absorbed', False, str(e))
        else:
            check(f'{variant}: duplicate replay absorbed', state() == (2,0), repr(state()))
        insert(c, f'{variant}: new negative pick still rejected', sql, (-1,'new'), 'Negative stock: movement exceeds stock of this batch in this location')
        check(f'{variant}: foreign keys intact', c.execute('PRAGMA foreign_key_check').fetchall() == [])
        check(f'{variant}: integrity ok', c.execute('PRAGMA integrity_check').fetchone()[0] == 'ok')

print(f'Checks: {sum(results)}/{len(results)} PASS; failed: {len(results)-sum(results)}')
sys.exit(0 if all(results) else 1)
