"""T-12/T-13 collaborative acceptance tests. Run from repository root.
python integrity/test_cold_chain.py [--seeded]
All seeded runs use temporary copies; no original database or raw file is touched.
"""
from pathlib import Path
from contextlib import closing
from datetime import datetime, timedelta
import argparse, os, shutil, sqlite3, subprocess, sys, tempfile

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = (ROOT/'schema/schema.sql').read_text(encoding='utf-8-sig')
TRIGGERS = (ROOT/'integrity/cold-chain.sql').read_text(encoding='utf-8-sig')
QUERY = (ROOT/'queries/first-query.sql').read_text(encoding='utf-8-sig')
BASE = datetime(2026,3,14,3,5)
FAIL = []

def check(label, actual, expected):
    ok = actual == expected
    print(f"{'PASS' if ok else 'FAIL'} | {label}: {actual!r} (expected {expected!r})", flush=True)
    if not ok: FAIL.append(label)

def rejects(c,label,sql,args=(),message=''):
    try: c.execute(sql,args)
    except sqlite3.IntegrityError as e:
        check(label, message in str(e), True)
        print('  SQLite:',e)
    else: check(label,'accepted','rejected')

def fixture():
    c=sqlite3.connect(':memory:', isolation_level=None)
    c.executescript(SCHEMA)
    c.executescript(TRIGGERS)
    c.executescript("""
    INSERT INTO staff VALUES(1,'Quality tester','quality'),(2,'Picker tester','picker');
    INSERT INTO product VALUES(1,'Chilled',1,2,8),(2,'Different band',1,2,15),(3,'Ambient',0,NULL,NULL);
    INSERT INTO supplier VALUES(1,'Test supplier');
    INSERT INTO location VALUES(1,'Healthy room',1),(2,'Affected room',1);
    INSERT INTO batch(batch_id,product_id,supplier_id,lot_no,expiry_date) VALUES
      (1,1,1,'L1','2026-09-01'),(2,2,1,'L2','2026-09-01'),(3,3,1,'L3','2026-09-01');
    INSERT INTO stock_movement(batch_id,location_id,qty,kind,ts,source_ref) VALUES
      (1,1,30,'receipt','2026-03-01T08:00:00','r1'),(1,2,70,'receipt','2026-03-01T08:00:00','r2'),
      (2,2,50,'receipt','2026-03-01T08:00:00','r3'),(3,2,40,'receipt','2026-03-01T08:00:00','r4');
    INSERT INTO customer VALUES(1,'Test customer');
    INSERT INTO customer_order(order_id,customer_id,status,created_at) VALUES(1,1,'created','2026-03-16T08:00:00');
    INSERT INTO order_line VALUES(1,1,100);
    """)
    return c

def reading(c,i,temp=10,loc=2):
    c.execute('INSERT INTO sensor_reading VALUES(?,?,?) ON CONFLICT(location_id,ts) DO NOTHING',
              (loc,(BASE+timedelta(minutes=i*5)).isoformat(),temp))

def holds(c): return c.execute('SELECT batch_id,location_id FROM quarantine_hold WHERE to_ts IS NULL ORDER BY 1,2').fetchall()

def shortage(c): return [(r[0],r[3],r[-1]) for r in c.execute(QUERY,{'as_of_date':'2026-03-16'})]

print('SQLite',sqlite3.sqlite_version)
with closing(fixture()) as c:
    for i in range(6): reading(c,i)
    check('isolated/25-minute excursion does not hold stock',holds(c),[])
    reading(c,6)
    check('30 minutes, product-specific band and affected room',holds(c),[(1,2)])
    check('hold starts at first qualifying sample',c.execute('SELECT from_ts FROM quarantine_hold').fetchone()[0],BASE.isoformat())
    check('split batch: 30 eligible, 70 short',shortage(c),[(1,30,70)])
    reading(c,6); reading(c,7)
    check('replay and continued excursion create no duplicate',holds(c),[(1,2)])
    check('one hold-open audit',c.execute('SELECT old_value,new_value,actor_id FROM audit_log').fetchall(),[(None,'open',0)])
    pick="INSERT INTO stock_movement(batch_id,location_id,qty,kind,ts,source_ref) VALUES(1,?,-1,'pick','2026-03-16T08:00:00',?)"
    rejects(c,'held room pick refused',pick,(2,'held-pick'),'active quarantine hold')
    c.execute(pick,(1,'healthy-pick'))
    check('healthy room pick allowed',c.execute("SELECT COUNT(*) FROM stock_movement WHERE source_ref='healthy-pick'").fetchone()[0],1)
    close="UPDATE quarantine_hold SET to_ts='2026-03-14T05:00:00',closed_by=?,outcome=?,reason=?"
    rejects(c,'picker release refused',close,(2,'released','assessment'),'Only quality staff')
    rejects(c,'quality release without assessment refused',close,(1,'released',''),'assessment reason')
    rejects(c,'destruction without ledger movement refused',close,(1,'destroyed','assessment'),'destruction movements')
    c.execute(close,(1,'released','Quality assessment complete'))
    check('quality release closes hold',holds(c),[])
    check('open and release audit attributed',c.execute('SELECT old_value,new_value,actor_id FROM audit_log ORDER BY audit_id').fetchall(),[(None,'open',0),('open','released',1)])
    check('foreign keys intact',c.execute('PRAGMA foreign_key_check').fetchall(),[])
with closing(fixture()) as c:
    for i in range(7): reading(c,i,5 if i==3 else 10)
    check('in-range reading interrupts window',holds(c),[])
with closing(fixture()) as c:
    for i in (0,1,2,4,5,6): reading(c,i)
    check('missing five-minute sample interrupts window',holds(c),[])
with closing(fixture()) as c:
    for i in range(6): reading(c,i)
    c.execute('INSERT INTO sensor_reading VALUES(?,?,?)',(2,(BASE+timedelta(minutes=27)).isoformat(),5))
    reading(c,6)
    check('off-grid in-range sample interrupts window',holds(c),[])

parser=argparse.ArgumentParser(); parser.add_argument('--seeded',action='store_true'); args=parser.parse_args()
if args.seeded:
    with tempfile.TemporaryDirectory(prefix='shelfwise-cold-chain-') as td:
        work=Path(td)
        for folder in ('generator','schema','queries','ingest'):
            shutil.copytree(ROOT/folder,work/folder,ignore=shutil.ignore_patterns('__pycache__'))
        for full in (False,True):
            mode='full' if full else 'small'
            p=subprocess.run([sys.executable,'generator/generate.py',*(['--full'] if full else [])],cwd=work,
                env={**os.environ,'PYTHONIOENCODING':'utf-8'},capture_output=True,text=True,encoding='utf-8',check=True)
            with closing(sqlite3.connect(work/'shelfwise.db')) as c:
                c.execute('PRAGMA foreign_keys=ON')
                before=[(r[0],r[-1]) for r in c.execute(QUERY,{'as_of_date':'2026-03-16'})]
                check(f'{mode} insulin not short before incident',any(r[0]==1 for r in before),False)
                # Explicit replay on this disposable seeded database only. Preserve the baseline on disk
                # outside this temporary workspace; never delete readings from a real/live database.
                readings=c.execute('SELECT location_id,ts,temp_c FROM sensor_reading ORDER BY location_id,ts').fetchall()
                c.execute('DELETE FROM sensor_reading'); c.commit()
                c.executescript(TRIGGERS)
                c.executemany('INSERT INTO sensor_reading VALUES(?,?,?)',readings); c.commit()
                n=len(holds(c))
                check(f'{mode} seeded open holds',n,96 if full else 11)
                check(f'{mode} insulin shortage after replay',[(r[0],r[-1]) for r in c.execute(QUERY,{'as_of_date':'2026-03-16'}) if r[0]==1],[(1,40)])
                check(f'{mode} one audit per open hold',c.execute('SELECT COUNT(*) FROM audit_log').fetchone()[0],n)
                c.executemany('INSERT INTO sensor_reading VALUES(?,?,?) ON CONFLICT(location_id,ts) DO NOTHING',readings); c.commit()
                check(f'{mode} repeated readings do not duplicate holds',len(holds(c)),n)
                check(f'{mode} foreign keys intact',c.execute('PRAGMA foreign_key_check').fetchall(),[])
                check(f'{mode} database integrity',c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
print('Failed checks:',FAIL)
sys.exit(bool(FAIL))
