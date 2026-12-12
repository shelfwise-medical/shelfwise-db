"""T-37 verification: fefo_pick_list (UC2).
Run: uv run python queries/test_fefo_pick_list.py
Part 1: hand-made fixture in memory (schema/schema.sql + integrity/cold-chain.sql).
Part 2: generated small dataset rebuilt in a temporary folder, with the planted cases
(insulin held in cold room 2, the expired 'hidden' batch, batches expiring within 30 days).
The repository's shelfwise.db and data/raw/ are not touched.
"""
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY = (ROOT / 'queries/fefo_pick_list.sql').read_text(encoding='utf-8-sig')
AS_OF = '2026-03-16'
checks = []


def check(label, ok, detail=''):
    checks.append(bool(ok))
    print(f'{"PASS" if ok else "FAIL"} | {label}' + (f' | {detail}' if detail else ''), flush=True)


def pick_list(con, order_id, as_of=AS_OF):
    """Rows as (action, batch_id, location_id, pick_qty)."""
    return [(r[0], r[4], r[7], r[8]) for r in con.execute(QUERY, {'order_id': order_id, 'as_of_date': as_of})]


# ── Part 1: fixture ─────────────────────────────────────────────────────────
print('SQLite', sqlite3.sqlite_version)
print('\n=== PART 1: FIXTURE ===')
with closing(sqlite3.connect(':memory:', isolation_level=None)) as c:
    for f in ('schema/schema.sql', 'integrity/cold-chain.sql'):
        c.executescript((ROOT / f).read_text(encoding='utf-8-sig'))
    c.executescript("""
        INSERT INTO product VALUES (1, 'Insulin pen', 1, 2.0, 8.0), (2, 'Gauze', 0, NULL, NULL);
        INSERT INTO supplier VALUES (1, 'Supplier');
        INSERT INTO location VALUES (1, 'Cold room 1', 1), (2, 'Cold room 2', 1), (3, 'Zone A', 0);
        INSERT INTO customer VALUES (1, 'Practice Guetersloh 3');
        -- insulin: 10 expires first (split 20 + 10), 11 later (50), 12 expired, 13 destroyed,
        --          14 expires between 10 and 11 but all of it sits in held cold room 2
        INSERT INTO batch VALUES (10, 1, 1, 'INS-A', '2026-04-15', 'released'),
                                 (11, 1, 1, 'INS-B', '2026-09-30', 'released'),
                                 (12, 1, 1, 'INS-X', '2026-03-16', 'released'),
                                 (13, 1, 1, 'INS-D', '2026-12-31', 'destroyed'),
                                 (14, 1, 1, 'INS-H', '2026-05-31', 'released'),
                                 (20, 2, 1, 'GZ-A',  '2027-01-31', 'released');
        INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES
            (10, 1, 20, 'receipt', '2026-03-01T08:00:00', 'R-10-1'),
            (10, 2, 10, 'receipt', '2026-03-01T08:00:00', 'R-10-2'),
            (11, 1, 50, 'receipt', '2026-03-01T08:00:00', 'R-11-1'),
            (12, 1, 99, 'receipt', '2026-03-01T08:00:00', 'R-12-1'),
            (13, 1, 99, 'receipt', '2026-03-01T08:00:00', 'R-13-1'),
            (14, 2, 99, 'receipt', '2026-03-01T08:00:00', 'R-14-2'),
            (20, 3, 10, 'receipt', '2026-03-01T08:00:00', 'R-20-3');
        INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason)
            VALUES (14, 2, '2026-03-14T02:00:00', 'excursion');
    """)

    def order(oid, lines, allocations=(), status='created'):
        c.execute("INSERT INTO customer_order (order_id, customer_id, status, created_at) "
                  "VALUES (?, 1, ?, '2026-03-15T09:00:00')", (oid, status))
        for pid, qty in lines:
            c.execute('INSERT INTO order_line VALUES (?, ?, ?)', (oid, pid, qty))
        for pid, bid, qty in allocations:
            c.execute('INSERT INTO allocation VALUES (?, ?, ?, ?)', (oid, pid, bid, qty))

    order(1, [(1, 45)])
    rows = pick_list(c, 1)
    check('1. FEFO: batch 10 first (room 1 then room 2), then batch 11',
          rows == [('PICK', 10, 1, 20), ('PICK', 10, 2, 10), ('PICK', 11, 1, 15)], repr(rows))
    check('1. expired (12), destroyed (13) and held (14) batches never offered',
          not {12, 13, 14} & {r[1] for r in rows}, repr(rows))

    order(2, [(1, 100)])
    rows = pick_list(c, 2)
    check('2. not enough eligible stock: all 80 offered, SHORT 20',
          rows[-1] == ('SHORT', None, None, 20) and sum(r[3] for r in rows if r[0] == 'PICK') == 80, repr(rows))

    # Another order reserves 25 of batch 10: only 5 of it is offered now
    order(3, [(1, 25)], [(1, 10, 25)], status='allocated')
    rows = pick_list(c, 1)
    check('3. stock reserved by another allocated order is not offered (25 of 30 in batch 10)',
          rows == [('PICK', 10, 2, 5), ('PICK', 11, 1, 40)], repr(rows))

    rows = pick_list(c, 3)
    check('4. an allocated order is picked from its own allocation, its reservation not subtracted',
          rows == [('PICK', 10, 1, 20), ('PICK', 10, 2, 5)], repr(rows))

    order(4, [(1, 5)], [(1, 11, 5)], status='allocated')
    rows = pick_list(c, 4)
    check('5. allocated to a later batch: list follows the allocation (what T-30 books), not FEFO',
          rows == [('PICK', 11, 1, 5)], repr(rows))

    order(5, [(1, 10), (2, 4)])
    rows = pick_list(c, 5)
    # 10 insulin: only 5 of batch 10 are free (order 3 reserves 25), and 5 of batch 11 (order 4 reserves 5 of 50)
    check('6. one list for several lines, ordered by product, other reservations respected',
          rows == [('PICK', 10, 2, 5), ('PICK', 11, 1, 5), ('PICK', 20, 3, 4)], repr(rows))

    rows = pick_list(c, 1, as_of='2026-04-15')
    check('7. as_of_date moves the expiry line: batch 10 expires on 2026-04-15 and is no longer offered',
          10 not in {r[1] for r in rows}, repr(rows))

    rows = pick_list(c, "' OR '1'='1")
    check("8. bound parameter: the injection string ' OR '1'='1 returns no rows", rows == [], repr(rows))

    # The pick list agrees with T-30: what it offers for an allocated order can be picked
    err = None
    try:
        c.execute("UPDATE customer_order SET status = 'picked', status_changed_at = '2026-03-16T08:00:00' "
                  "WHERE order_id = 3")
    except sqlite3.DatabaseError as e:
        err = str(e)
    booked = c.execute("SELECT batch_id, location_id, -qty FROM stock_movement WHERE source_ref LIKE 'OPK-00003-%' "
                       "ORDER BY 1, 2").fetchall()
    check('9. T-30 books exactly the rows the pick list showed for order 3',
          err is None and booked == [(10, 1, 20), (10, 2, 5)], err or repr(booked))

# ── Part 2: generated small dataset ─────────────────────────────────────────
print('\n=== PART 2: GENERATED SMALL DATASET ===')


def run(root, *args):
    r = subprocess.run([sys.executable, *args], cwd=root, capture_output=True, text=True,
                       encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    if r.returncode:
        print(r.stdout, r.stderr)
        raise RuntimeError(f'Command failed: {args}')
    return r.stdout


try:
    with tempfile.TemporaryDirectory(prefix='shelfwise-t37-') as tmp:
        root = Path(tmp)
        for folder in ('schema', 'integrity', 'generator', 'ingest', 'queries'):
            shutil.copytree(ROOT / folder, root / folder,
                            ignore=shutil.ignore_patterns('__pycache__', '*.db', '*.db-wal', '*.db-shm'))
        gen = run(root, 'generator/generate.py')
        db = root / 'ingested.db'
        out = run(root, 'ingest/ingest.py', '--rebuild', '--db', str(db))
        check('small rebuild loads with 0 rejected rows', 'Rejected rows: 0' in out)
        with closing(sqlite3.connect(db, isolation_level=None)) as c:
            def held(b, l):
                return c.execute('SELECT 1 FROM quarantine_hold WHERE batch_id = ? AND location_id = ? '
                                 'AND to_ts IS NULL', (b, l)).fetchone() is not None

            # Planted case 6: the Monday insulin order; its only batch is held in cold room 2
            insulin_order = c.execute("SELECT order_id FROM customer_order "
                                      "WHERE created_at = '2026-03-16T07:30:00'").fetchone()[0]
            rows = pick_list(c, insulin_order)
            check(f'insulin order {insulin_order}: nothing to pick, SHORT 40 (only lot is held)',
                  rows == [('SHORT', None, None, 40)], repr(rows))

            # Every open order: no held, expired or destroyed row; PICK + SHORT = what is needed
            bad, total = [], 0
            for (oid,) in c.execute("SELECT order_id FROM customer_order "
                                    "WHERE status IN ('created', 'allocated')").fetchall():
                rows = pick_list(c, oid)
                total += len(rows)
                need = c.execute('SELECT SUM(qty) FROM order_line WHERE order_id = ?', (oid,)).fetchone()[0] or 0
                for action, b, l, q in rows:
                    if action == 'PICK':
                        st, exp = c.execute('SELECT status, expiry_date FROM batch WHERE batch_id = ?', (b,)).fetchone()
                        if held(b, l) or st != 'released' or exp <= AS_OF or q <= 0:
                            bad.append((oid, b, l))
                if sum(r[3] for r in rows) != need:
                    bad.append((oid, 'sum', sum(r[3] for r in rows), need))
            check('every open order: no held, expired or destroyed lot, and PICK + SHORT = ordered qty',
                  not bad and total > 0, repr(bad[:3]) if bad else f'{total} rows')

            # Planted 'hidden' product: its expired batch (250 units) is never offered
            hidden_expired = c.execute("SELECT batch_id FROM batch WHERE expiry_date = '2026-03-01'").fetchall()
            offered = {r[1] for (oid,) in c.execute("SELECT order_id FROM customer_order").fetchall()
                       for r in pick_list(c, oid)}
            check('planted expired batch never offered', hidden_expired and not ({b for (b,) in hidden_expired} & offered),
                  repr(hidden_expired))

            # Planted case 4: batches expiring within 30 days are offered first
            soon = c.execute("""
                SELECT b.product_id, b.batch_id FROM batch AS b
                WHERE b.status = 'released' AND b.expiry_date > ? AND b.expiry_date <= date(?, '+30 days')
                  AND (SELECT SUM(qty) FROM stock_movement AS m WHERE m.batch_id = b.batch_id
                         AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h WHERE h.batch_id = m.batch_id
                                         AND h.location_id = m.location_id AND h.to_ts IS NULL)) > 0
                ORDER BY b.product_id, b.expiry_date""", (AS_OF, AS_OF)).fetchall()
            first_ok = []
            for pid, bid in soon:
                c.execute('BEGIN')
                c.execute("INSERT INTO customer_order (order_id, customer_id, created_at) "
                          "VALUES (99999, 1, '2026-03-16T08:00:00')")
                c.execute('INSERT INTO order_line VALUES (99999, ?, 1)', (pid,))
                rows = pick_list(c, 99999)
                c.execute('ROLLBACK')
                earliest = c.execute("""
                    SELECT b.batch_id FROM batch AS b JOIN stock_movement AS m ON m.batch_id = b.batch_id
                    WHERE b.product_id = ? AND b.status = 'released' AND b.expiry_date > ?
                      AND NOT EXISTS (SELECT 1 FROM quarantine_hold AS h WHERE h.batch_id = m.batch_id
                                      AND h.location_id = m.location_id AND h.to_ts IS NULL)
                    GROUP BY b.batch_id, m.location_id HAVING SUM(m.qty) > 0
                    ORDER BY b.expiry_date, b.lot_no LIMIT 1""", (pid, AS_OF)).fetchone()[0]
                first_ok.append(bool(rows) and rows[0][0] == 'PICK' and rows[0][1] == earliest)
            print(f'INFO | {len(soon)} batches expiring within 30 days with eligible stock')
            check('planted expiring-soon batches: a new order for their product picks the first-expiring lot first',
                  soon and all(first_ok), repr(first_ok))
except Exception as exc:
    check('generated dataset part completed without exception', False, repr(exc))

print(f'\nChecks: {sum(checks)}/{len(checks)} PASS; failed: {len(checks) - sum(checks)}')
sys.exit(0 if checks and all(checks) else 1)
