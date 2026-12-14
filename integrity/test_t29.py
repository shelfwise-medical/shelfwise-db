"""T-29 verification: one reservation and fulfilment rule for the shortage query,
fefo_pick_list and the atomic-picking trigger.

Run: uv run python integrity/test_t29.py           (fixture + small dataset)
     uv run python integrity/test_t29.py --full    (fixture + full dataset, about 2 minutes)

The rule (integrity/order-rules.md sections 2 and 7):
  * free stock of a batch for an order = eligible stock (released, not expired, rooms without
    an open hold, rooms with more than zero) minus what OTHER allocated orders reserve on it,
    never below zero; the reservation is taken from the batch's rooms in room order first
  * an order line counts as covered only by its allocations; the part of a line with no
    allocation is outstanding demand (shortage query), a SHORT row (fefo_pick_list), and a
    reason to refuse allocated -> picked (trigger)

Part 1 builds the two cases reported on 11 Dec in memory. Part 2 generates a dataset in a
temporary folder, checks that the answer key of the first query is unchanged, and picks every
allocated order: the trigger accepts exactly the orders fefo_pick_list shows without a SHORT
row, and writes exactly its PICK rows. The repository's shelfwise.db and data/raw/ are not touched.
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
FULL = '--full' in sys.argv
PICK_TS = '2026-03-16T08:00:00'
AS_OF = '2026-03-16'
FIRST_QUERY = (ROOT / 'queries/first-query.sql').read_text(encoding='utf-8-sig')
FEFO = (ROOT / 'queries/fefo_pick_list.sql').read_text(encoding='utf-8-sig')
try:
    import yaml
    DATASETTE = yaml.safe_load((ROOT / 'interface/metadata.yml').read_text(encoding='utf-8'))[
        'databases']['shelfwise']['queries']['shortage_list']['sql']
except ImportError:                       # Datasette's copy is checked only where PyYAML is installed
    DATASETTE = None
# Answer keys of the integrated build, (product, shortage). Since 14 Dec a reservation on a batch whose
# rooms are all held counts as shortage: small adds (4, 8); full changes 12, 15, 45 and 49 (T-28 evidence of
# 10 Dec has the earlier key).
KEYS = {
    'small': [(1, 40), (2, 207), (3, 12), (4, 8), (5, 20), (6, 21), (7, 50), (8, 20)],
    'full': [(1, 40), (5, 60), (12, 34), (15, 41), (16, 137), (30, 38), (37, 76), (45, 22), (49, 31),
             (67, 50), (76, 40), (90, 51), (94, 22), (103, 27), (125, 43), (130, 59), (176, 56)],
}
checks = []


def check(label, ok, detail=''):
    checks.append(bool(ok))
    print(f'{"PASS" if ok else "FAIL"} | {label}' + (f' | {detail}' if detail else ''), flush=True)


def pick(con, order_id, ts=PICK_TS):
    try:
        con.execute("UPDATE customer_order SET status = 'picked', status_changed_at = ? WHERE order_id = ?",
                    (ts, order_id))
        return None
    except sqlite3.DatabaseError as e:
        return str(e)


def movements(con, order_id):
    return sorted((b, l, -q) for b, l, q in con.execute(
        'SELECT batch_id, location_id, qty FROM stock_movement WHERE source_ref LIKE ?',
        (f'OPK-{order_id:05d}-%',)))


def fefo(con, order_id):
    """(picks, shorts): picks as sorted (batch, room, qty); shorts as sorted (product, qty)."""
    rows = con.execute(FEFO, {'order_id': order_id, 'as_of_date': AS_OF}).fetchall()
    picks = sorted((r[4], r[7], r[8]) for r in rows if r[0] == 'PICK')
    shorts = sorted((r[1], r[8]) for r in rows if r[0] == 'SHORT')
    return picks, shorts


SHORTAGE_COLS = ('eligible_stock_qty', 'allocated_qty', 'safe_available_qty', 'outstanding_demand_qty',
                 'unsafe_reserved_qty', 'shortage_qty')


def shortage(con, sql=FIRST_QUERY):
    """{product_id: (eligible, counted reservations, safe available, demand, unsafe reserved, shortage)}"""
    cur = con.execute(sql, {'as_of_date': AS_OF})
    names = [d[0] for d in cur.description]
    return {r[names.index('product_id')]: tuple(r[names.index(n)] for n in SHORTAGE_COLS) for r in cur}


def status(con, order_id):
    return con.execute('SELECT status FROM customer_order WHERE order_id = ?', (order_id,)).fetchone()[0]


# ── Part 1: the two reported cases ──────────────────────────────────────────
print('SQLite', sqlite3.sqlite_version)
print('\n=== PART 1: FIXTURE ===')
with closing(sqlite3.connect(':memory:', isolation_level=None)) as c:
    for f in ('schema/schema.sql', 'integrity/cold-chain.sql'):
        c.executescript((ROOT / f).read_text(encoding='utf-8-sig'))
    c.executescript("""
        INSERT INTO product VALUES (1, 'Saline', 0, NULL, NULL), (2, 'Gauze', 0, NULL, NULL),
                                   (3, 'Syringe', 0, NULL, NULL), (4, 'Insulin', 1, 2.0, 8.0);
        INSERT INTO supplier VALUES (1, 'Supplier');
        INSERT INTO location VALUES (1, 'Zone A', 0), (2, 'Zone B', 0), (3, 'Cold room', 1);
        INSERT INTO customer VALUES (1, 'Practice');
        -- batch 10: 80 saline; batch 20: 30 gauze; batch 30: syringes 20 + 20 in two rooms;
        -- batch 40: insulin in the cold room, which gets a hold at 2026-03-14T02:00
        INSERT INTO batch VALUES (10, 1, 1, 'SAL-A', '2027-01-31', 'released'),
                                 (20, 2, 1, 'GZ-A',  '2027-01-31', 'released'),
                                 (30, 3, 1, 'SYR-A', '2027-01-31', 'released'),
                                 (40, 4, 1, 'INS-A', '2027-01-31', 'released');
        INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES
            (10, 1, 80, 'receipt', '2026-03-01T08:00:00', 'R-10'),
            (20, 1, 30, 'receipt', '2026-03-01T08:00:00', 'R-20'),
            (30, 1, 20, 'receipt', '2026-03-01T08:00:00', 'R-30-1'),
            (30, 2, 20, 'receipt', '2026-03-01T08:00:00', 'R-30-2'),
            (40, 3, 50, 'receipt', '2026-03-01T08:00:00', 'R-40');
        INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) VALUES
            (40, 3, '2026-03-14T02:00:00', 'excursion');
    """)

    def order(oid, product, qty, allocations):
        c.execute("INSERT INTO customer_order (order_id, customer_id, status, created_at) "
                  "VALUES (?, 1, 'allocated', '2026-03-15T09:00:00')", (oid,))
        c.execute('INSERT INTO order_line VALUES (?, ?, ?)', (oid, product, qty))
        for bid, aq in allocations:
            c.execute('INSERT INTO allocation VALUES (?, ?, ?, ?)', (oid, product, bid, aq))

    # Case 1: demand 100, only 60 allocated
    print('\nCase 1: order 1 asks for 100 saline, 60 allocated on batch 10 (80 eligible)')
    order(1, 1, 100, [(10, 60)])
    p, s = fefo(c, 1)
    check('1. fefo_pick_list: PICK 60 and SHORT 40 for the unallocated part',
          p == [(10, 1, 60)] and s == [(1, 40)], f'{p} {s}')
    row = shortage(c).get(1)
    check('1. first query: the 40 count as outstanding demand (80 eligible - 60 reserved = 20 safe, short 20)',
          row == (80, 60, 20, 40, 0, 20), repr(row))
    err = pick(c, 1)
    check('1. trigger refuses allocated -> picked with the message',
          err is not None and 'not fully allocated' in err, err or 'accepted')
    check('1. order stays allocated, no movement written', status(c, 1) == 'allocated' and movements(c, 1) == [])
    c.execute('UPDATE allocation SET qty = 80 WHERE order_id = 1')  # 80 of 100: still 20 missing
    check('1. still refused while 20 are missing', 'not fully allocated' in (pick(c, 1) or ''))

    # Case 2: 30 eligible, 25 reserved by another order, a second order allocated 10
    print('\nCase 2: batch 20 has 30 eligible; order 2 reserves 25, order 3 is allocated 10')
    order(2, 2, 25, [(20, 25)])
    order(3, 2, 10, [(20, 10)])
    p, s = fefo(c, 3)
    check('2. fefo_pick_list for order 3: PICK 5 / SHORT 5', p == [(20, 1, 5)] and s == [(2, 5)], f'{p} {s}')
    row = shortage(c).get(2)
    check('2. first query: product short by 5 (30 counted of 35 reserved, 5 unsafe, safe available 0)',
          row == (30, 30, 0, 0, 5, 5), repr(row))
    err = pick(c, 3)
    check('2. trigger refuses order 3 with the message (it used to accept and deduct 10)',
          err is not None and 'other allocated orders reserve' in err, err or 'accepted')
    check('2. order 3 stays allocated, no movement written', status(c, 3) == 'allocated' and movements(c, 3) == [])
    p, s = fefo(c, 2)
    check('2. order 2 is short too while order 3 also reserves (PICK 20 / SHORT 5)',
          p == [(20, 1, 20)] and s == [(2, 5)], f'{p} {s}')
    check('2. trigger refuses order 2 for the same reason', 'other allocated orders reserve' in (pick(c, 2) or ''))
    c.execute("UPDATE customer_order SET status = 'cancelled', cancelled_at = ? WHERE order_id = 3", (PICK_TS,))
    p, s = fefo(c, 2)
    err = pick(c, 2)
    check('2. after order 3 is cancelled: fefo PICK 25, trigger accepts and books the same 25',
          s == [] and err is None and movements(c, 2) == p == [(20, 1, 25)], f'{err} {p} {movements(c, 2)}')

    # Rooms: the trigger books the rooms fefo_pick_list shows
    print('\nRooms: batch 30 has 20 in room 1 and 20 in room 2; order 4 reserves 15, order 5 is allocated 10')
    order(4, 3, 15, [(30, 15)])
    order(5, 3, 10, [(30, 10)])
    p, s = fefo(c, 5)
    err = pick(c, 5)
    check('3. fefo for order 5: 5 from room 1 (15 reserved there) and 5 from room 2',
          p == [(30, 1, 5), (30, 2, 5)] and s == [], f'{p} {s}')
    check('3. trigger accepts and writes exactly the fefo rows', err is None and movements(c, 5) == p,
          f'{err} {movements(c, 5)}')
    err = pick(c, 4)
    check('3. order 4 then picks its 15 from what is left', err is None and movements(c, 4) == [(30, 1, 15)],
          f'{err} {movements(c, 4)}')

    # Held stock is still refused by the trigger and by a direct pick
    print('\nHeld stock: batch 40 is under a hold opened 2026-03-14T02:00')
    order(6, 4, 5, [(40, 5)])
    p, s = fefo(c, 6)
    err = pick(c, 6)
    check('4. held stock: fefo SHORT 5 and the trigger refuses with the hold message',
          p == [] and s == [(4, 5)] and err is not None and 'quarantine hold' in err, f'{p} {s} {err}')
    ins = ("INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) "
           "VALUES (40, 3, -2, 'pick', ?, ?)")
    try:
        c.execute(ins, ('2026-03-15T08:00:00', 'PCK-AFTER'))
        check('4. a direct pick from the held room is refused', False, 'accepted')
    except sqlite3.DatabaseError as e:
        check('4. a direct pick from the held room is refused', 'quarantine hold' in str(e), str(e))
    row = shortage(c).get(4)
    check('4. first query: the 5 reserved on a batch whose rooms are all held count as shortage '
          '(0 eligible, 5 unsafe, short 5; before 14 Dec the reservation dropped out)',
          row == (0, 0, 0, 0, 5, 5), repr(row))

    # The backlog case of T-29 (finding of 7 Dec): 100 units split over two rooms, a hold on the
    # room with 70, so 30 eligible; 50 reserved by an allocated order, 100 demanded by a new one.
    print('\nBacklog case: batch 50 has 30 + 70 units, the 70 are held; 50 reserved, 100 more demanded')
    c.executescript("""
        INSERT INTO product VALUES (5, 'Vaccine', 1, 2.0, 8.0);
        INSERT INTO location VALUES (4, 'Cold room 2', 1);
        INSERT INTO batch VALUES (50, 5, 1, 'VAC-A', '2027-01-31', 'released');
        INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) VALUES
            (50, 3, 30, 'receipt', '2026-03-01T08:00:00', 'R-50-3'),
            (50, 4, 70, 'receipt', '2026-03-01T08:00:00', 'R-50-4');
        INSERT INTO quarantine_hold (batch_id, location_id, from_ts, reason) VALUES
            (50, 4, '2026-03-14T02:00:00', 'excursion');
    """)
    order(7, 5, 50, [(50, 50)])
    c.execute("INSERT INTO customer_order (order_id, customer_id, status, created_at) "
              "VALUES (8, 1, 'created', '2026-03-15T09:00:00')")
    c.execute('INSERT INTO order_line VALUES (8, 5, 100)')
    row = shortage(c).get(5)
    check('5. first query: 30 eligible, 30 of the 50 counted, safe available 0 (was -20), 20 unsafe, short 120',
          row == (30, 30, 0, 100, 20, 120), repr(row))
    p, s = fefo(c, 7)
    check('5. fefo_pick_list for the reserving order: PICK 30 / SHORT 20', p == [(50, 3, 30)] and s == [(5, 20)],
          f'{p} {s}')
    check('5. trigger refuses it with the hold message', 'quarantine hold' in (pick(c, 7) or ''))
    if DATASETTE:
        check('fixture: Datasette shortage_list gives the same rows as first-query.sql',
              shortage(c, DATASETTE) == shortage(c))

    neg = c.execute('SELECT COUNT(*) FROM (SELECT 1 FROM stock_movement GROUP BY batch_id, location_id '
                    'HAVING SUM(qty) < 0)').fetchone()[0]
    check('fixture: no negative stock anywhere', neg == 0, str(neg))


# ── Part 2: generated dataset ───────────────────────────────────────────────
name = 'full' if FULL else 'small'
print(f'\n=== PART 2: GENERATED {name.upper()} DATASET ===')


def run(root, *args):
    r = subprocess.run([sys.executable, *args], cwd=root, capture_output=True, text=True,
                       encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    if r.returncode:
        print(r.stdout, r.stderr)
        raise RuntimeError(f'Command failed: {args}')
    return r.stdout


try:
    with tempfile.TemporaryDirectory(prefix='shelfwise-t29-') as tmp:
        root = Path(tmp)
        for folder in ('schema', 'integrity', 'generator', 'ingest', 'queries'):
            shutil.copytree(ROOT / folder, root / folder,
                            ignore=shutil.ignore_patterns('__pycache__', '*.db', '*.db-wal', '*.db-shm'))
        run(root, 'generator/generate.py', *(['--full'] if FULL else []))
        db = root / 'ingested.db'
        out = run(root, 'ingest/ingest.py', '--rebuild', '--db', str(db))
        check(f'{name}: rebuild loads with 0 rejected rows', 'Rejected rows: 0' in out)
        with closing(sqlite3.connect(db, isolation_level=None)) as c:
            key = sorted((p, s[-1]) for p, s in shortage(c).items())
            check(f'{name}: first query answer key unchanged', key == KEYS[name], repr(key))
            neg_safe = [p for p, s in shortage(c).items() if s[2] < 0]
            check(f'{name}: safe available is never negative', not neg_safe, repr(neg_safe))
            if DATASETTE:
                check(f'{name}: Datasette shortage_list gives the same rows as first-query.sql',
                      shortage(c, DATASETTE) == shortage(c))
            orders = [r[0] for r in c.execute(
                "SELECT order_id FROM customer_order WHERE status = 'allocated' ORDER BY order_id")]
            agree, accepted, refused, bad = 0, 0, {}, []
            for oid in orders:
                p, s = fefo(c, oid)
                before = c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0]
                err = pick(c, oid)
                if err is None:
                    accepted += 1
                    ok = not s and movements(c, oid) == p
                else:
                    refused[err] = refused.get(err, 0) + 1
                    ok = bool(s) and status(c, oid) == 'allocated' and \
                        c.execute('SELECT COUNT(*) FROM stock_movement').fetchone()[0] == before
                agree += ok
                if not ok:
                    bad.append((oid, err, p, s, movements(c, oid)))
            print(f'INFO | {len(orders)} allocated orders: accepted {accepted}, refused {sum(refused.values())}: {refused}')
            check(f'{name}: at least one real allocated order picked', accepted > 0, str(accepted))
            check(f'{name}: trigger and fefo_pick_list agree on every allocated order '
                  '(accepted = no SHORT row and the same PICK rows; refused = a SHORT row, nothing written)',
                  not bad, f'{agree}/{len(orders)}; first disagreements: {bad[:3]!r}')
            neg = c.execute('SELECT COUNT(*) FROM (SELECT 1 FROM stock_movement GROUP BY batch_id, location_id '
                            'HAVING SUM(qty) < 0)').fetchone()[0]
            check(f'{name}: no negative stock after picking', neg == 0, str(neg))
except Exception as exc:
    check('generated dataset part completed without exception', False, repr(exc))

print(f'\nChecks: {sum(checks)}/{len(checks)} PASS; failed: {len(checks) - sum(checks)}')
sys.exit(0 if checks and all(checks) else 1)
