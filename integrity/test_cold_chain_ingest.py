"""T-12/T-13 compatibility with the actual CSV loader, before T-28 wiring.
Uses temporary copies, explicitly installs both SQL files before ingest, and
never rewrites the normal database or raw data. Run from repository root.
"""
from contextlib import closing
from pathlib import Path
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
checks = []

def check(label, actual, expected):
    ok = actual == expected
    checks.append(ok)
    print(f'{"PASS" if ok else "FAIL"} | {label}: {actual!r} (expected {expected!r})', flush=True)
    if not ok:
        raise AssertionError(label)

def run(root, *args):
    start = time.perf_counter()
    r = subprocess.run([sys.executable,*args], cwd=root, text=True, encoding='utf-8',
        capture_output=True, env={**os.environ,'PYTHONIOENCODING':'utf-8'})
    print(f'RUN | {" ".join(args)} | {time.perf_counter()-start:.3f} s | exit {r.returncode}', flush=True)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    return r.stdout

def shortages(c, query):
    rows = c.execute(query, {'as_of_date':'2026-03-16'})
    names = [x[0] for x in rows.description]
    return sorted((r[names.index('product_id')],r[names.index('shortage_qty')]) for r in rows)

def snapshot(c):
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    return {t:c.execute(f'SELECT * FROM "{t}" ORDER BY '+','.join(str(i+1) for i in range(len(c.execute(f'PRAGMA table_info("{t}")').fetchall())))).fetchall() for t in tables}

print('SQLite', sqlite3.sqlite_version)
print('Scope: explicit pre-load activation and real ingestion; normal T-28 --rebuild not changed.')
try:
    with tempfile.TemporaryDirectory(prefix='shelfwise-cold-ingest-') as td:
        work = Path(td)
        for folder in ('generator','schema','queries','ingest','integrity'):
            shutil.copytree(ROOT/folder, work/folder, ignore=shutil.ignore_patterns('__pycache__','*.db','*.db-wal','*.db-shm'))
        schema = (work/'schema/schema.sql').read_text(encoding='utf-8-sig')
        triggers = (work/'integrity/cold-chain.sql').read_text(encoding='utf-8-sig')
        query = (work/'queries/first-query.sql').read_text(encoding='utf-8-sig')
        for size, target in [('small',11),('full',96)]:
            print('\n=== '+size.upper()+' ===',flush=True)
            out = run(work,'generator/generate.py',*(['--full'] if size=='full' else []))
            planted = sorted((int(p),int(q)) for p,q in re.findall(r'product (\d+) \(.*?\) is short by (\d+)',out))
            with closing(sqlite3.connect(work/'shelfwise.db')) as g:
                baseline = shortages(g,query)
                check(size+' generator answer key',baseline,planted)
                gen = snapshot(g)
            db = work/'integrated.db'
            db.unlink(missing_ok=True)
            with closing(sqlite3.connect(db)) as c:
                c.executescript(schema)
                c.executescript(triggers)
                installed = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
                check(size+' canonical and cold-chain triggers installed', {'trg_no_negative_stock','trg_sensor_excursion','trg_hold_authorized_close','trg_hold_open_audit','trg_hold_close_audit','trg_no_held_pick'} <= installed,True)
            out = run(work,'ingest/ingest.py','--db','integrated.db')
            check(size+' initial load rejects/FK', 'Rejected rows: 0' in out and 'Foreign key check: 0 problems' in out,True)
            with closing(sqlite3.connect(db)) as c:
                first = snapshot(c)
                for t in gen:
                    if t not in ('quarantine_hold','audit_log'):
                        if t == 'stock_movement':
                            # Surrogate IDs need not match; the source_ref is the natural key.
                            equal = sorted(r[1:] for r in first[t]) == sorted(r[1:] for r in gen[t])
                        else:
                            equal = first[t] == gen[t]
                        if not equal:
                            raise AssertionError(f'{size}: source data differs in {t}')
                check(size+' all baseline source tables unchanged',True,True)
                check(size+' active holds',c.execute('SELECT count(*) FROM quarantine_hold WHERE to_ts IS NULL').fetchone()[0],target)
                check(size+' one opening audit per hold',c.execute("SELECT count(*) FROM quarantine_hold h WHERE (SELECT count(*) FROM audit_log a WHERE a.table_name='quarantine_hold' AND a.record_id=h.hold_id AND a.old_value IS NULL AND a.new_value='open' AND a.actor_id=h.opened_by)=1").fetchone()[0],target)
                check(size+' audit count',len(first['audit_log']),target)
                check(size+' insulin shortage',[(p,q) for p,q in shortages(c,query) if p==1],[(1,40)])
                print('Integrated shortage key:',shortages(c,query),flush=True)
                check(size+' integrity',c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
                check(size+' foreign keys',c.execute('PRAGMA foreign_key_check').fetchall(),[])
            out = run(work,'ingest/ingest.py','--db','integrated.db')
            check(size+' replay rejects/FK','Rejected rows: 0' in out and 'Foreign key check: 0 problems' in out,True)
            with closing(sqlite3.connect(db)) as c:
                c.execute('PRAGMA foreign_keys=ON')
                check(size+' exact replay stability (all table contents)',snapshot(c)==first,True)
                check(size+' replay foreign keys',c.execute('PRAGMA foreign_key_check').fetchall(),[])
                bid,loc,qty = c.execute("SELECT h.batch_id,h.location_id,SUM(m.qty) FROM quarantine_hold h JOIN stock_movement m ON m.batch_id=h.batch_id AND m.location_id=h.location_id WHERE h.to_ts IS NULL GROUP BY h.hold_id HAVING SUM(m.qty)>0 LIMIT 1").fetchone()
                insert = "INSERT INTO stock_movement(batch_id,location_id,qty,kind,ts,source_ref) VALUES(?,?,?,?,?,?)"
                try:
                    c.execute(insert,(bid,loc,-1,'pick','2026-03-16T08:00:00','test:cold:pick'))
                except sqlite3.IntegrityError as e:
                    check(size+' new held pick refused','active quarantine hold' in str(e),True)
                else:
                    raise AssertionError('Held pick accepted')
                c.rollback()
                # Separate disposable demonstration, after replay stability is established.
                c.execute("INSERT INTO staff(staff_id,name,role) VALUES(9001,'Test quality','quality')")
                hold_id = c.execute('SELECT hold_id FROM quarantine_hold WHERE batch_id=? AND location_id=? AND to_ts IS NULL',(bid,loc)).fetchone()[0]
                c.execute(insert,(bid,loc,-qty,'destruction','2026-03-16T08:00:00','test:cold:destroy'))
                c.execute("UPDATE quarantine_hold SET to_ts='2026-03-16T08:05:00',closed_by=9001,outcome='destroyed',reason='Quality destruction assessment' WHERE hold_id=?",(hold_id,))
                check(size+' destruction closes hold',c.execute('SELECT outcome FROM quarantine_hold WHERE hold_id=?',(hold_id,)).fetchone()[0],'destroyed')
                check(size+' destruction audit',c.execute("SELECT old_value,new_value,actor_id FROM audit_log WHERE table_name='quarantine_hold' AND record_id=? ORDER BY audit_id",(hold_id,)).fetchall(),[(None,'open',0),('open','destroyed',9001)])
                c.rollback()
except Exception as exc:
    print('FAIL |',repr(exc),flush=True)
    sys.exit(1)
print(f'Checks: {sum(checks)}/{len(checks)} PASS; failed: {len(checks)-sum(checks)}',flush=True)
sys.exit(0 if checks and all(checks) else 1)
