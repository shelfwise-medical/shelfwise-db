"""T-27 verification. Rebuild and replay disposable small/full databases.
Run: uv run python integrity/test_t27.py
No normal database/raw files are changed. Timings are single observed runs,
not the five-run index proof assigned separately in T-31.
"""
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
checks = []

def check(label, ok, detail=''):
    checks.append(bool(ok))
    print(f'{"PASS" if ok else "FAIL"} | {label}' + (f' | {detail}' if detail else ''), flush=True)

def run(root, *args):
    print('RUN | ' + ' '.join(args), flush=True)
    t = time.perf_counter()
    r = subprocess.run([sys.executable,*args], cwd=root, capture_output=True,
                       text=True, encoding='utf-8', env={**os.environ,'PYTHONIOENCODING':'utf-8'})
    elapsed = time.perf_counter()-t
    print(r.stdout, end='', flush=True)
    if r.stderr:
        print(r.stderr, flush=True)
    print(f'ELAPSED | {elapsed:.3f} s | exit {r.returncode}', flush=True)
    if r.returncode:
        raise RuntimeError(f'Command failed: {args}')
    return r.stdout, elapsed

EXPECTED = {'small': [(2,32),(7,50),(8,20)],
            'full': None}
# Full answer key is parsed from the generator's independently planted cases.
# The small answer key is additionally fixed in the backlog.
def snapshot(db, query):
    with closing(sqlite3.connect(db)) as c:
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        counts = {t:c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
        cols = c.execute(query, {'as_of_date':'2026-03-16'})
        names = [x[0] for x in cols.description]
        shortages = sorted((r[names.index('product_id')], r[names.index('shortage_qty')]) for r in cols)
        neg = c.execute('SELECT COUNT(*) FROM (SELECT batch_id,location_id FROM stock_movement GROUP BY batch_id,location_id HAVING SUM(qty)<0)').fetchone()[0]
        dips = c.execute("SELECT COUNT(*) FROM (SELECT SUM(qty) OVER (PARTITION BY batch_id,location_id ORDER BY ts,movement_id ROWS UNBOUNDED PRECEDING) AS bal FROM stock_movement) WHERE bal<0").fetchone()[0]
        fk = c.execute('PRAGMA foreign_key_check').fetchall()
        integrity = c.execute('PRAGMA integrity_check').fetchall()
        return counts, shortages, neg, dips, fk, integrity

print('SQLite', sqlite3.sqlite_version, flush=True)
print('Scope: integrated build (cold chain installed by ingest.py, T-28), canonical schema, single-run elapsed times.', flush=True)
# Since T-28 the rebuild also opens quarantine holds from the sensor file. The generator's own
# database has no holds, so those two tables and the first query are compared separately.
COLD = {'quarantine_hold', 'audit_log'}
def zero_rejects(out):
    return bool(re.search(r'^Rejected rows: 0$', out, re.M)) and 'Foreign key check: 0 problems' in out
def source_only(snap):
    counts, shortages, *rest = snap
    return {t: n for t, n in counts.items() if t not in COLD}, rest
try:
    with tempfile.TemporaryDirectory(prefix='shelfwise-t27-') as tmp:
        root = Path(tmp)
        for folder in ('schema','integrity','generator','ingest','queries'):
            shutil.copytree(ROOT/folder, root/folder, ignore=shutil.ignore_patterns('__pycache__','*.db','*.db-wal','*.db-shm'))
        sql = (root/'schema/schema.sql').read_text(encoding='utf-8-sig')
        query = (root/'queries/first-query.sql').read_text(encoding='utf-8-sig')
        with closing(sqlite3.connect(':memory:')) as c:
            c.executescript(sql)
            n = c.execute("SELECT count(*) FROM sqlite_master WHERE type='trigger' AND name='trg_no_negative_stock'").fetchone()[0]
            check('canonical negative-stock trigger installed once',n==1,str(n))
            check('duplicate SQL file removed',not (root/'integrity/triggers.sql').exists())
            keys = [r[2] for r in c.execute('PRAGMA index_info(ix_movement_batch_location)')]
            check('composite index columns',keys==['batch_id','location_id'],repr(keys))
            lookup = 'EXPLAIN QUERY PLAN SELECT COALESCE(SUM(qty),0) FROM stock_movement WHERE batch_id=? AND location_id=?'
            c.execute('DROP INDEX ix_movement_batch_location')
            print('PLAN BEFORE |',c.execute(lookup,(1,1)).fetchall(),flush=True)
            c.execute('CREATE INDEX ix_movement_batch_location ON stock_movement(batch_id,location_id)')
            plan = c.execute(lookup,(1,1)).fetchall()
            check('lookup uses composite index',any('ix_movement_batch_location' in str(r) for r in plan),repr(plan))
        out,_ = run(root,'integrity/test_integrity_corrections.py')
        check('canonical focused regression suite', 'Checks: 94/94 PASS; failed: 0' in out)
        for size in ('small','full'):
            print('\n=== '+size.upper()+' ===',flush=True)
            out,gt = run(root,'generator/generate.py',*(['--full'] if size=='full' else []))
            check(size+' generator internal checks', all(x in out for x in ['negative stock: 0','inserted in time order: 0','match: True']))
            if size=='full':
                check('full generator <60 s',gt<60,f'{gt:.3f} s')
            base=snapshot(root/'shelfwise.db',query)
            planted=sorted((int(pid),int(miss)) for pid,miss in re.findall(r'product (\d+) \(.*?\) is short by (\d+)',out))
            check(size+' generated expected shortages', bool(planted) and base[1]==planted and (size!='small' or planted==EXPECTED['small']),repr((base[1],planted)))
            check(size+' generated stock/FK/integrity',base[2:]==(0,0,[],[('ok',)]),repr(base[2:]))
            db=root/'ingested.db'
            out,it=run(root,'ingest/ingest.py','--rebuild','--db',str(db))
            check(size+' rebuild zero rejects/FK',zero_rejects(out))
            if size=='full':
                check('full rebuild <60 s',it<60,f'{it:.3f} s')
            first=snapshot(db,query)
            check(size+' rebuild matches generator counts/checks; insulin short 40 from the holds',source_only(first)==source_only(base) and (1,40) in first[1],repr(first))
            out,rt=run(root,'ingest/ingest.py','--db',str(db))
            check(size+' replay zero rejects/FK',zero_rejects(out))
            second=snapshot(db,query)
            check(size+' replay counts/shortages/checks unchanged',second==first,repr(second))
            # Compare actual source table values, not just row counts.
            with closing(sqlite3.connect(db)) as c:
                c.execute('ATTACH ? AS gen',(str(root/'shelfwise.db'),))
                equal=True
                for table in (t for t in base[0] if t not in COLD):
                    cols=', '.join('"'+r[1]+'"' for r in c.execute(f'PRAGMA table_info("{table}")') if r[1]!='movement_id')
                    for a,b in [('main','gen'),('gen','main')]:
                        diff=c.execute(f'SELECT COUNT(*) FROM (SELECT {cols} FROM {a}."{table}" EXCEPT SELECT {cols} FROM {b}."{table}")').fetchone()[0]
                        equal &= diff==0
                check(size+' replayed table contents match generator',equal)
            out,_=run(root,'integrity/test_t10.py',str(db))
            check(size+' original T-10 test uses installed trigger', 'OK, rejected: Negative stock:' in out and 'OK, exact pick accepted' in out and 'FAIL:' not in out)
            out,_=run(root,'integrity/test_t11.py',str(db))
            check(size+' T-11 status regression',all(x in out for x in ('OK, created -> shipped rejected','OK, created -> allocated accepted','OK, allocated -> created rejected')) and 'FAIL:' not in out)
except Exception as exc:
    check('verification completed without exception',False,repr(exc))
print(f'Checks: {sum(checks)}/{len(checks)} PASS; failed: {len(checks)-sum(checks)}',flush=True)
sys.exit(0 if checks and all(checks) else 1)
