"""T-30 verification: atomic picking (decision A).
Run: uv run python integrity/test_t30.py
Part 1 builds a small fixture in memory from schema/schema.sql + integrity/cold-chain.sql.
Part 2 generates the small dataset in a temporary folder, rebuilds it with ingest.py and
picks real allocated orders. The repository's shelfwise.db and data/raw/ are not touched.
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
PICK_TS = '2026-03-16T08:00:00'   # reference time of the seeded data (order-rules.md section 6)
checks = []


def check(label, ok, detail=''):
    checks.append(bool(ok))
    print(f'{"PASS" if ok else "FAIL"} | {label}' + (f' | {detail}' if detail else ''), flush=True)


def build(con):
    for f in ('schema/schema.sql', 'integrity/cold-chain.sql'):
        con.executescript((ROOT / f).read_text(encoding='utf-8-sig'))


def pick(con, order_id, ts=PICK_TS):
    """Try allocated -> picked. Returns None if accepted, else the database's message."""
    try:
        con.execute("UPDATE customer_order SET status = 'picked', status_changed_at = ? WHERE order_id = ?",
                    (ts, order_id))
        return None
    except sqlite3.DatabaseError as e:
        return str(e)


def state(con, order_id):
    status = con.execute('SELECT status FROM customer_order WHERE order_id = ?', (order_id,)).fetchone()[0]
    moves = con.execute("SELECT batch_id, location_id, qty, source_ref FROM stock_movement "
                        "WHERE source_ref LIKE ? ORDER BY batch_id, location_id",
                        (f'OPK-{order_id:05d}-%',)).fetchall()
    return status, moves


# ── Part 1: fixture ─────────────────────────────────────────────────────────
print('SQLite', sqlite3.sqlite_version)
print('\n=== PART 1: FIXTURE ===')
with closing(sqlite3.connect(':memory:', isolation_level=None)) as c:
    build(c)
    c.executescript("""
        INSERT INTO staff VALUES (1, 'Anshpreet', 'picker');
        INSERT INTO product VALUES (1, 'Insulin pen', 1, 2.0, 8.0), (2, 'Gauze', 0, NULL, NULL);
        INSERT INTO supplier VALUES (1, 'Supplier');
        INSERT INTO location VALUES (1, 'Cold room 1', 1), (2, 'Cold room 2', 1), (3, 'Zone A', 0);
        INSERT INTO customer VALUES (1, 'Practice Guetersloh 3');
        -- batch 10: insulin split over two rooms (30 + 20)
        -- batch 11: insulin, all 50 in cold room 2, which gets a hold
        -- batch 12: insulin, 20 in room 1 (free) and 30 in room 2 (held)
        -- batch 20: gauze, 100 in zone A; batch 21: gauze, expired on the pick date
        INSERT INTO batch VALUES (10, 1, 1, 'INS-A', '2026-06-30', 'released'),
                                 (11, 1, 1, 'INS-B', '2026-07-31', 'released'),
                                 (12, 1, 1, 'INS-C', '2026-08-31', 'released'),
                                 (20, 2, 1, 'GZ-A',  '2027-01-31', 'released'),
                                 (21, 2, 1, 'GZ-B',  '2026-03-16', 'released');
        INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES
            (10, 1, 30, 'receipt', '2026-03-01T08:00:00', 'R-10-1'),
            (10, 2, 20, 'receipt', '2026-03-01T08:00:00', 'R-10-2'),
            (11, 2, 50, 'receipt', '2026-03-01T08:00:00', 'R-11-2'),
            (12, 1, 20, 'receipt', '2026-03-01T08:00:00', 'R-12-1'),
            (12, 2, 30, 'receipt', '2026-03-01T08:00:00', 'R-12-2'),
            (20, 3, 100, 'receipt', '2026-03-01T08:00:00', 'R-20-3'),
            (21, 3, 10, 'receipt', '2026-03-01T08:00:00', 'R-21-3');
        INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) VALUES
            (11, 2, '2026-03-14T02:00:00', 'excursion'),
            (12, 2, '2026-03-14T02:00:00', 'excursion');
    """)

    def order(oid, lines):
        """lines: [(product_id, batch_id, qty)]; creates an 'allocated' order."""
        c.execute("INSERT INTO customer_order (order_id, customer_id, status, created_at) "
                  "VALUES (?, 1, 'allocated', '2026-03-15T09:00:00')", (oid,))
        for pid, bid, qty in lines:
            c.execute('INSERT OR IGNORE INTO order_line VALUES (?, ?, 0 + ?)', (oid, pid, qty))
            c.execute('INSERT INTO allocation VALUES (?, ?, ?, ?)', (oid, pid, bid, qty))

    # 1. Split pick over two rooms
    order(1, [(1, 10, 40)])
    err = pick(c, 1)
    st, mv = state(c, 1)
    check('1. allocated -> picked accepted', err is None, err or '')
    check('1. status is picked', st == 'picked', st)
    check('1. 40 taken as 30 from room 1 and 10 from room 2',
          mv == [(10, 1, -30, 'OPK-00001-0010-01'), (10, 2, -10, 'OPK-00001-0010-02')], repr(mv))
    ts = c.execute("SELECT DISTINCT ts || ' ' || kind FROM stock_movement WHERE source_ref LIKE 'OPK-00001-%'").fetchall()
    check('1. movements are kind pick at the pick time', ts == [(PICK_TS + ' pick',)], repr(ts))

    # 2. Atomic: one good line + one held line -> nothing changes
    order(2, [(2, 20, 5), (1, 11, 10)])
    before = c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]
    err = pick(c, 2)
    st, mv = state(c, 2)
    after = c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]
    check('2. pick with held stock rejected with the message',
          err is not None and 'Cannot pick stock under active quarantine hold' in err, err or 'accepted')
    check('2. order stays allocated and no movement is written (not even for the good line)',
          st == 'allocated' and mv == [] and before == after, f'{st}, {mv}, {before}->{after}')

    # 3. Held room is skipped when free rooms cover the allocation
    order(3, [(1, 12, 15)])
    err = pick(c, 3)
    st, mv = state(c, 3)
    check('3. held room skipped, 15 picked from the free room only',
          err is None and mv == [(12, 1, -15, 'OPK-00003-0012-01')], err or repr(mv))

    # 4. Held part needed -> rejected
    order(4, [(1, 12, 10)])     # only 5 free left in room 1, 30 held in room 2
    err = pick(c, 4)
    check('4. allocation that needs held stock rejected',
          err is not None and 'quarantine hold' in err and state(c, 4) == ('allocated', []), err or 'accepted')

    # 5. Expired batch
    order(5, [(2, 21, 5)])
    err = pick(c, 5)
    check('5. expired batch rejected',
          err is not None and 'expired or destroyed' in err and state(c, 5) == ('allocated', []), err or 'accepted')

    # 6. Destroyed batch
    c.execute("UPDATE batch SET status = 'destroyed' WHERE batch_id = 20")
    order(6, [(2, 20, 5)])
    err = pick(c, 6)
    check('6. destroyed batch rejected', err is not None and 'expired or destroyed' in err, err or 'accepted')
    c.execute("UPDATE batch SET status = 'released' WHERE batch_id = 20")

    # 7. More than on hand
    order(7, [(2, 20, 500)])
    err = pick(c, 7)
    check('7. more than on hand rejected',
          err is not None and 'Not enough stock' in err and state(c, 7) == ('allocated', []), err or 'accepted')

    # 8. No pick time
    order(8, [(2, 20, 5)])
    err = pick(c, 8, ts=None)
    check('8. pick without status_changed_at rejected', err is not None and 'status_changed_at' in err, err or 'accepted')

    # 9. No allocations
    c.execute("INSERT INTO customer_order (order_id, customer_id, status, created_at) "
              "VALUES (9, 1, 'allocated', '2026-03-15T09:00:00')")
    err = pick(c, 9)
    check('9. order without allocations rejected', err is not None and 'no allocations' in err, err or 'accepted')

    # 10. Picked twice is impossible (T-11 keeps picked -> picked a no-op, picked -> allocated refused)
    err = pick(c, 1)
    n = c.execute("SELECT COUNT(*) FROM stock_movement WHERE source_ref LIKE 'OPK-00001-%'").fetchone()[0]
    check('10. updating a picked order again writes no second set of movements', n == 2, f'{n} movements')

    # 11. Other status changes do not pick
    order(11, [(2, 20, 5)])
    c.execute("UPDATE customer_order SET status = 'cancelled', cancelled_at = ? WHERE order_id = 11", (PICK_TS,))
    check('11. allocated -> cancelled writes no pick movement', state(c, 11) == ('cancelled', []))

    # 12. Direct pick rows (demo record_pick) still work
    try:
        c.execute("INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref, created_by) "
                  "VALUES (20, 3, -3, 'pick', ?, 'PCK-DEMO-1', 1)", (PICK_TS,))
        check('12. direct pick insert (record_pick) still accepted', True)
    except sqlite3.DatabaseError as e:
        check('12. direct pick insert (record_pick) still accepted', False, str(e))

    neg = c.execute('SELECT COUNT(*) FROM (SELECT 1 FROM stock_movement GROUP BY batch_id, location_id '
                    'HAVING SUM(qty) < 0)').fetchone()[0]
    check('fixture: no negative stock anywhere', neg == 0, str(neg))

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
    with tempfile.TemporaryDirectory(prefix='shelfwise-t30-') as tmp:
        root = Path(tmp)
        for folder in ('schema', 'integrity', 'generator', 'ingest', 'queries'):
            shutil.copytree(ROOT / folder, root / folder,
                            ignore=shutil.ignore_patterns('__pycache__', '*.db', '*.db-wal', '*.db-shm'))
        run(root, 'generator/generate.py')
        db = root / 'ingested.db'
        out = run(root, 'ingest/ingest.py', '--rebuild', '--db', str(db))
        check('small rebuild with the T-30 triggers loads with 0 rejected rows', 'Rejected rows: 0' in out)
        with closing(sqlite3.connect(db, isolation_level=None)) as c:
            orders = [r[0] for r in c.execute(
                "SELECT order_id FROM customer_order WHERE status = 'allocated' ORDER BY order_id")]
            print(f'INFO | {len(orders)} allocated orders in the small dataset')
            accepted, refused, bad = 0, {}, []
            for oid in orders:
                movements_before = c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]
                err = pick(c, oid)
                st, mv = state(c, oid)
                if err is None:
                    accepted += 1
                    alloc = c.execute('SELECT batch_id, qty FROM allocation WHERE order_id = ?', (oid,)).fetchall()
                    picked = {}
                    for bid, _, qty, _ in mv:
                        picked[bid] = picked.get(bid, 0) - qty
                    if st != 'picked' or picked != dict(alloc):
                        bad.append((oid, st, picked, dict(alloc)))
                else:
                    refused[err] = refused.get(err, 0) + 1
                    if st != 'allocated' or mv or \
                            c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0] != movements_before:
                        bad.append((oid, st, err))
            print(f'INFO | accepted {accepted}, refused {sum(refused.values())}: {refused}')
            check('small: at least one real allocated order picked', accepted > 0, str(accepted))
            check('small: every accepted pick moved exactly its allocations; every refusal changed nothing',
                  not bad, repr(bad[:3]))
            neg = c.execute('SELECT COUNT(*) FROM (SELECT 1 FROM stock_movement GROUP BY batch_id, location_id '
                            'HAVING SUM(qty) < 0)').fetchone()[0]
            check('small: no negative stock after picking', neg == 0, str(neg))
        out = run(root, 'integrity/test_t11.py', str(db))
        check('small: T-11 status regression still passes', 'FAIL:' not in out and out.count('OK,') == 3)
        out = run(root, 'integrity/test_t10.py', str(db))
        check('small: T-10 negative-stock regression still passes',
              'FAIL:' not in out and 'OK, rejected: Negative stock' in out and 'OK, exact pick accepted' in out)
except Exception as exc:
    check('generated dataset part completed without exception', False, repr(exc))

print(f'\nChecks: {sum(checks)}/{len(checks)} PASS; failed: {len(checks) - sum(checks)}')
sys.exit(0 if checks and all(checks) else 1)
