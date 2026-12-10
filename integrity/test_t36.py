"""T-36 verification: full order lifecycle and cancellation that puts stock back.
Run: uv run python integrity/test_t36.py
Part 1 builds a small fixture in memory from schema/schema.sql + integrity/cold-chain.sql.
Part 2 generates the small dataset in a temporary folder, rebuilds it with ingest.py and
runs real orders through the lifecycle. The repository's shelfwise.db and data/raw/ are not touched.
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
TS = '2026-03-16T08:00:00'   # reference time of the seeded data (order-rules.md section 6)
CANCEL_TS = '2026-03-16T10:00:00'
checks = []


def check(label, ok, detail=''):
    checks.append(bool(ok))
    print(f'{"PASS" if ok else "FAIL"} | {label}' + (f' | {detail}' if detail else ''), flush=True)


def set_status(con, oid, status, **extra):
    """Change the status; returns None if accepted, else the database's message."""
    cols = {'status': status, 'status_changed_at': TS, **extra}
    sql = 'UPDATE customer_order SET ' + ', '.join(f'{k} = ?' for k in cols) + ' WHERE order_id = ?'
    try:
        con.execute(sql, (*cols.values(), oid))
        return None
    except sqlite3.DatabaseError as e:
        return str(e)


def cancel(con, oid, by=1, at=CANCEL_TS):
    return set_status(con, oid, 'cancelled', cancelled_at=at, cancelled_by=by, cancel_reason='customer request')


def status(con, oid):
    return con.execute('SELECT status FROM customer_order WHERE order_id = ?', (oid,)).fetchone()[0]


def rooms(con, bid):
    """On hand per room of one batch: {location_id: qty}."""
    return dict(con.execute('SELECT location_id, SUM(qty) FROM stock_movement WHERE batch_id = ? '
                            'GROUP BY location_id', (bid,)).fetchall())


def order_moves(con, oid):
    """Pick and cancel rows of one order: [(source_ref, location_id, qty, kind, created_by)]."""
    return con.execute("SELECT source_ref, location_id, qty, kind, created_by FROM stock_movement "
                       "WHERE source_ref LIKE ? OR source_ref LIKE ? ORDER BY source_ref",
                       (f'OPK-{oid:05d}-%', f'cancel:OPK-{oid:05d}-%')).fetchall()


# ── Part 1: fixture ─────────────────────────────────────────────────────────
print('SQLite', sqlite3.sqlite_version)
print('\n=== PART 1: FIXTURE ===')
with closing(sqlite3.connect(':memory:', isolation_level=None)) as c:
    for f in ('schema/schema.sql', 'integrity/cold-chain.sql'):
        c.executescript((ROOT / f).read_text(encoding='utf-8-sig'))
    c.executescript("""
        INSERT INTO staff VALUES (1, 'Anshpreet', 'picker');
        INSERT INTO product VALUES (1, 'Insulin pen', 1, 2.0, 8.0);
        INSERT INTO supplier VALUES (1, 'Supplier');
        INSERT INTO location VALUES (1, 'Cold room 1', 1), (2, 'Cold room 2', 1);
        INSERT INTO customer VALUES (1, 'Practice Guetersloh 3');
        -- batch 10: 60 in cold room 1 and 40 in cold room 2
        INSERT INTO batch VALUES (10, 1, 1, 'INS-A', '2026-06-30', 'released');
        INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES
            (10, 1, 60, 'receipt', '2026-03-01T08:00:00', 'R-10-1'),
            (10, 2, 40, 'receipt', '2026-03-01T08:00:00', 'R-10-2');
    """)

    def new_order(oid, qty, allocate=True):
        """A 'created' order for qty of batch 10; optionally allocated."""
        c.execute("INSERT INTO customer_order (order_id, customer_id, created_at) VALUES (?, 1, '2026-03-15T09:00:00')", (oid,))
        c.execute('INSERT INTO order_line VALUES (?, 1, ?)', (oid, qty))
        if allocate:
            c.execute('INSERT INTO allocation VALUES (?, 1, 10, ?)', (oid, qty))
            return set_status(c, oid, 'allocated')

    # 1. Full lifecycle created → allocated → picked → packed → shipped
    new_order(1, 10)
    steps = [(s, set_status(c, 1, s), len(order_moves(c, 1))) for s in ('picked', 'packed', 'shipped')]
    check('1. created -> allocated -> picked -> packed -> shipped accepted',
          all(err is None for _, err, _ in steps) and status(c, 1) == 'shipped', repr(steps))
    check('1. pick movements written at picked only, none added by packed or shipped',
          [n for _, _, n in steps] == [1, 1, 1], repr([n for _, _, n in steps]))
    check('1. stock after shipping: 50 in room 1, 40 in room 2', rooms(c, 10) == {1: 50, 2: 40}, repr(rooms(c, 10)))
    err = cancel(c, 1)
    check('1. shipped order cannot be cancelled', err is not None and 'Invalid order status transition' in err
          and status(c, 1) == 'shipped' and len(order_moves(c, 1)) == 1, err or 'accepted')

    # 2. Skipping a step is refused
    new_order(2, 5, allocate=False)
    err = set_status(c, 2, 'picked')
    check('2. created -> picked (skipping allocated) refused', err is not None and status(c, 2) == 'created', err or 'accepted')

    # 3. Cancel a picked order: stock goes back to the same rooms
    before = rooms(c, 10)
    new_order(3, 70)                       # 50 from room 1 + 20 from room 2
    set_status(c, 3, 'picked')
    picked = rooms(c, 10)
    err = cancel(c, 3)
    mv = order_moves(c, 3)
    check('3. picked order: 70 taken from two rooms', picked == {1: 0, 2: 20}, repr(picked))
    check('3. cancel from picked accepted', err is None and status(c, 3) == 'cancelled', err or '')
    check('3. stock back in the same rooms as before the pick', rooms(c, 10) == before, f'{before} -> {rooms(c, 10)}')
    check('3. one adjustment per pick row, cancel: prefix, opposite qty, cancelled_by recorded',
          mv == [('OPK-00003-0010-01', 1, -50, 'pick', 0), ('OPK-00003-0010-02', 2, -20, 'pick', 0),
                 ('cancel:OPK-00003-0010-01', 1, 50, 'adjustment', 1),
                 ('cancel:OPK-00003-0010-02', 2, 20, 'adjustment', 1)], repr(mv))
    ts = c.execute("SELECT DISTINCT ts FROM stock_movement WHERE source_ref LIKE 'cancel:OPK-00003-%'").fetchall()
    check('3. adjustments are booked at cancelled_at', ts == [(CANCEL_TS,)], repr(ts))

    # 4. Cancel a packed order
    new_order(4, 30)
    set_status(c, 4, 'picked')
    set_status(c, 4, 'packed')
    err = cancel(c, 4)
    check('4. cancel from packed puts the stock back', err is None and rooms(c, 10) == before
          and len(order_moves(c, 4)) == 2, err or repr(rooms(c, 10)))

    # 5. Cancel an allocated order: nothing to put back
    n = c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]
    new_order(5, 10)
    err = cancel(c, 5)
    check('5. cancel from allocated writes no movement',
          err is None and c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0] == n, err or '')

    # 6. Cancel a created order
    new_order(6, 10, allocate=False)
    err = cancel(c, 6)
    check('6. cancel from created accepted, no movement', err is None and order_moves(c, 6) == [], err or '')

    # 7. Atomic: an invalid cancel changes neither the order nor the stock
    new_order(7, 15)
    set_status(c, 7, 'picked')
    stock = rooms(c, 10)
    err = set_status(c, 7, 'cancelled')    # no cancelled_at: CHECK fails
    check('7. cancel without cancelled_at refused; order stays picked, no stock returned',
          err is not None and status(c, 7) == 'picked' and rooms(c, 10) == stock and len(order_moves(c, 7)) == 1,
          err or 'accepted')
    cancel(c, 7)

    # 8. A cancelled order stays cancelled; cancel cannot run twice
    n = c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]
    err = set_status(c, 3, 'picked')
    check('8. cancelled -> picked refused, no second set of adjustments',
          err is not None and status(c, 3) == 'cancelled'
          and c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0] == n, err or 'accepted')

    # 9. Returned stock can really be picked again
    new_order(9, 90)                       # all of room 1 (50) + all of room 2 (40)
    err = set_status(c, 9, 'picked')
    check('9. returned stock can be picked by another order', err is None and rooms(c, 10) == {1: 0, 2: 0},
          err or repr(rooms(c, 10)))
    cancel(c, 9)

    # 10. Stock returned into a held room stays blocked
    new_order(10, 60)                      # 50 from room 1 + 10 from room 2
    set_status(c, 10, 'picked')
    c.execute("INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) "
              "VALUES (10, 2, '2026-03-16T09:00:00', 'excursion')")
    err = cancel(c, 10)
    check('10. cancel accepted while room 2 is held; stock goes back there', err is None and rooms(c, 10) == {1: 50, 2: 40},
          err or repr(rooms(c, 10)))
    new_order(11, 60)                      # needs 10 from the held room
    err = set_status(c, 11, 'picked')
    check('10. returned stock in the held room cannot be picked',
          err is not None and 'quarantine hold' in err and status(c, 11) == 'allocated', err or 'accepted')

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
    with tempfile.TemporaryDirectory(prefix='shelfwise-t36-') as tmp:
        root = Path(tmp)
        for folder in ('schema', 'integrity', 'generator', 'ingest', 'queries'):
            shutil.copytree(ROOT / folder, root / folder,
                            ignore=shutil.ignore_patterns('__pycache__', '*.db', '*.db-wal', '*.db-shm'))
        run(root, 'generator/generate.py')
        db = root / 'ingested.db'
        out = run(root, 'ingest/ingest.py', '--rebuild', '--db', str(db))
        check('small rebuild with the T-36 trigger loads with 0 rejected rows', 'Rejected rows: 0' in out)
        with closing(sqlite3.connect(db, isolation_level=None)) as c:
            # Lifecycle on real allocated orders: pick, pack, ship whatever the cold chain allows
            shipped = 0
            for (oid,) in c.execute("SELECT order_id FROM customer_order WHERE status = 'allocated'").fetchall():
                if all(set_status(c, oid, s) is None for s in ('picked', 'packed', 'shipped')):
                    shipped += 1
            check('small: at least one real allocated order runs picked -> packed -> shipped', shipped > 0, str(shipped))

            # Cancel every picked and packed order of the dataset
            targets = c.execute("SELECT order_id FROM customer_order WHERE status IN ('picked', 'packed')").fetchall()
            stock_before = dict(((b, l), q) for b, l, q in c.execute(
                'SELECT batch_id, location_id, SUM(qty) FROM stock_movement GROUP BY 1, 2'))
            picked_qty = {}
            for (oid,) in targets:
                for b, l, q in c.execute("SELECT batch_id, location_id, -qty FROM stock_movement "
                                         "WHERE kind = 'pick' AND source_ref LIKE ?", (f'OPK-{oid:05d}-%',)):
                    picked_qty[(b, l)] = picked_qty.get((b, l), 0) + q
            errors = [e for (oid,) in targets if (e := cancel(c, oid, by=0))]
            print(f'INFO | {len(targets)} picked/packed orders cancelled, {sum(picked_qty.values())} units returned')
            check('small: every picked/packed order cancelled', targets and not errors, repr(errors[:3]))
            stock_after = dict(((b, l), q) for b, l, q in c.execute(
                'SELECT batch_id, location_id, SUM(qty) FROM stock_movement GROUP BY 1, 2'))
            expected = {k: stock_before.get(k, 0) + picked_qty.get(k, 0) for k in stock_after}
            check('small: each batch and room got back exactly what those orders had picked',
                  stock_after == expected, f'{sum(stock_after.values()) - sum(stock_before.values())} units')
            unbalanced = c.execute("""
                SELECT COUNT(*) FROM (
                  SELECT o.order_id FROM customer_order AS o
                  JOIN stock_movement AS m
                    ON m.source_ref LIKE printf('OPK-%05d-%%', o.order_id)
                    OR m.source_ref LIKE printf('cancel:OPK-%05d-%%', o.order_id)
                  WHERE o.status = 'cancelled'
                  GROUP BY o.order_id HAVING SUM(m.qty) <> 0)""").fetchone()[0]
            check('small: every cancelled order nets to zero in the ledger', unbalanced == 0, str(unbalanced))
            neg = c.execute('SELECT COUNT(*) FROM (SELECT 1 FROM stock_movement GROUP BY batch_id, location_id '
                            'HAVING SUM(qty) < 0)').fetchone()[0]
            check('small: no negative stock', neg == 0, str(neg))
        out = run(root, 'integrity/test_t30.py')
        check('T-30 test still passes with the T-36 trigger', 'failed: 0' in out, out.strip().splitlines()[-1])
except Exception as exc:
    check('generated dataset part completed without exception', False, repr(exc))

print(f'\nChecks: {sum(checks)}/{len(checks)} PASS; failed: {len(checks) - sum(checks)}')
sys.exit(0 if checks and all(checks) else 1)
