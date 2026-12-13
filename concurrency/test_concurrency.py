"""Evidence for T-34: concurrent writers on one SQLite file, with and without WAL and busy_timeout.

Run from the repo root, after generator/generate.py has written data/raw/:
    uv run python concurrency/test_concurrency.py                 # 5 seconds per configuration
    uv run python concurrency/test_concurrency.py --seconds 10 --raw <folder with the full raw files>

What it does:
1. Builds a fresh integrated database from the raw files with ingest/ingest.py --rebuild, in a
   temporary folder (the repository's shelfwise.db is not touched).
2. For each configuration, copies that database and starts four separate processes at the same time:
     sensor     inserts an in-range temperature reading for the cold room of the excursion (one statement = one transaction)
     receiving  inserts a receipt movement (one statement = one transaction)
     picker     reads the stock of a batch in a room and, if there is stock, inserts a pick of 1,
                in ONE transaction (read, then write), as the warehouse does it
     planner    runs the first query (queries/first-query.sql) again and again (read only)
   Each process works as fast as it can (1 ms pause) for the given time: far more than the warehouse
   ever writes, so the test shows where locking starts.
3. Counts for every process: attempts, successes, "database is locked" errors, and the latency.
4. Checks afterwards that every reported success is in the database (no write was lost), that no
   stock is negative, and that PRAGMA integrity_check is ok.

Configurations:
  A  rollback journal (SQLite default), busy_timeout 0
  B  rollback journal, busy_timeout 5000 ms
  C  WAL, busy_timeout 0
  D  WAL, busy_timeout 5000 ms                                   (proposed setting)
  E  WAL, busy_timeout 5000 ms, but the picker starts its transaction with plain BEGIN
     (deferred) instead of BEGIN IMMEDIATE: shows why read-then-write must start IMMEDIATE
"""
import argparse
import multiprocessing as mp
import os
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUERY = (ROOT / "queries" / "first-query.sql").read_text(encoding="utf-8-sig")
CONFIGS = [
    ("A", "DELETE", 0, "IMMEDIATE", "rollback journal, busy_timeout 0"),
    ("B", "DELETE", 5000, "IMMEDIATE", "rollback journal, busy_timeout 5000 ms"),
    ("C", "WAL", 0, "IMMEDIATE", "WAL, busy_timeout 0"),
    ("D", "WAL", 5000, "IMMEDIATE", "WAL, busy_timeout 5000 ms (proposed)"),
    ("E", "WAL", 5000, "DEFERRED", "WAL, busy_timeout 5000 ms, picker uses plain BEGIN"),
]
ROLES = ["sensor", "receiving", "picker", "planner"]
T0 = datetime(2026, 3, 17)                       # the day after the seeded data: new events only


def worker(role, db, timeout_ms, begin, tag, start_at, stop_at, pairs, cold_room, queue):
    con = sqlite3.connect(db, timeout=timeout_ms / 1000, isolation_level=None)
    con.execute("PRAGMA foreign_keys = ON")
    s = {"attempts": 0, "ok": 0, "locked": 0, "other": 0, "inserted": 0, "lat": [], "errors": set()}
    move = ("INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) "
            "VALUES (?, ?, ?, ?, ?, ?)")
    while time.time() < start_at:                # all four processes start together
        time.sleep(0.001)
    i = 0
    while time.time() < stop_at:
        i += 1
        s["attempts"] += 1
        t = time.perf_counter()
        try:
            if role == "sensor":
                ts = (T0 + timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%S")
                con.execute("INSERT INTO sensor_reading (location_id, ts, temp_c) VALUES (?, ?, ?)",
                            (cold_room, ts, 5.0))
                s["inserted"] += 1
            elif role == "receiving":
                b, loc = pairs[i % len(pairs)]
                con.execute(move, (b, loc, 5, "receipt", T0.strftime("%Y-%m-%dT%H:%M:%S"), f"T34-{tag}-RCV-{i}"))
                s["inserted"] += 1
            elif role == "picker":
                b, loc = pairs[(i * 7) % len(pairs)]
                con.execute(f"BEGIN {begin}")
                try:
                    stock = con.execute("SELECT COALESCE(SUM(qty), 0) FROM stock_movement "
                                        "WHERE batch_id = ? AND location_id = ?", (b, loc)).fetchone()[0]
                    if stock > 0:
                        con.execute(move, (b, loc, -1, "pick", T0.strftime("%Y-%m-%dT%H:%M:%S"),
                                           f"T34-{tag}-PCK-{i}"))
                        picked = 1
                    else:
                        picked = 0
                    con.execute("COMMIT")
                    s["inserted"] += picked
                except BaseException:
                    if con.in_transaction:
                        con.execute("ROLLBACK")
                    raise
            else:
                con.execute(QUERY, {"as_of_date": "2026-03-16"}).fetchall()
            s["ok"] += 1
            s["lat"].append((time.perf_counter() - t) * 1000)
        except sqlite3.OperationalError as e:
            if "locked" in str(e) or "busy" in str(e):
                s["locked"] += 1
            else:
                s["other"] += 1
            s["errors"].add(str(e))
        except sqlite3.Error as e:                   # any other refusal is counted, never hidden
            s["other"] += 1
            s["errors"].add(f"{type(e).__name__}: {e}")
        time.sleep(0.001)
    con.close()
    s["errors"] = sorted(s["errors"])
    queue.put((role, s))


def run_config(base, tmp, cfg, seconds, pairs, cold_room):
    tag, journal, timeout_ms, begin, label = cfg
    db = tmp / f"config-{tag}.db"
    shutil.copy(base, db)
    con = sqlite3.connect(db)
    mode = con.execute(f"PRAGMA journal_mode = {journal}").fetchone()[0]
    holds_before = con.execute("SELECT COUNT(*) FROM quarantine_hold").fetchone()[0]
    con.close()
    queue = mp.Queue()
    start_at = time.time() + 1.5                 # time for the processes to start on Windows
    procs = [mp.Process(target=worker, args=(r, str(db), timeout_ms, begin, tag, start_at,
                                              start_at + seconds, pairs, cold_room, queue)) for r in ROLES]
    for p in procs:
        p.start()
    results = dict(queue.get() for _ in procs)
    for p in procs:
        p.join()

    con = sqlite3.connect(db)
    found = {
        "sensor": con.execute("SELECT COUNT(*) FROM sensor_reading WHERE ts >= ?",
                              (T0.strftime("%Y-%m-%dT%H:%M:%S"),)).fetchone()[0],
        "receiving": con.execute("SELECT COUNT(*) FROM stock_movement WHERE source_ref LIKE ?",
                                 (f"T34-{tag}-RCV-%",)).fetchone()[0],
        "picker": con.execute("SELECT COUNT(*) FROM stock_movement WHERE source_ref LIKE ?",
                              (f"T34-{tag}-PCK-%",)).fetchone()[0],
    }
    negative = con.execute("SELECT COUNT(*) FROM (SELECT SUM(qty) AS s FROM stock_movement "
                           "GROUP BY batch_id, location_id HAVING s < 0)").fetchone()[0]
    integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
    holds_after = con.execute("SELECT COUNT(*) FROM quarantine_hold").fetchone()[0]
    con.close()
    return {"tag": tag, "label": label, "mode": mode, "results": results, "found": found,
            "negative": negative, "integrity": integrity, "holds": (holds_before, holds_after)}


def pct(values, p):
    if not values:
        return float("nan")
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p / 100 * (len(values) - 1))))]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--seconds", type=float, default=5)
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        base = tmp / "base.db"
        r = subprocess.run([sys.executable, "ingest/ingest.py", "--rebuild", "--raw", str(args.raw),
                            "--db", str(base), "--rejects", str(tmp / "rejects.csv")],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if r.returncode or "Rejected rows: 0" not in r.stdout:
            sys.exit("could not build the base database:\n" + r.stdout + r.stderr)
        con = sqlite3.connect(base)
        movements, readings = (con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                               for t in ("stock_movement", "sensor_reading"))
        busiest = con.execute("SELECT MAX(n) FROM (SELECT COUNT(*) AS n FROM stock_movement "
                              "GROUP BY substr(ts, 1, 16))").fetchone()[0]
        days = con.execute("SELECT julianday(MAX(ts)) - julianday(MIN(ts)) FROM stock_movement").fetchone()[0]
        # (batch, room) pairs in the normal zones with stock: no cold room, so no hold is involved
        pairs = con.execute("""SELECT m.batch_id, m.location_id FROM stock_movement m
                               JOIN location l USING (location_id) WHERE l.is_cold_room = 0
                               GROUP BY m.batch_id, m.location_id HAVING SUM(m.qty) > 0
                               ORDER BY m.batch_id, m.location_id LIMIT 40""").fetchall()
        # the sensor writes in-range readings for the cold room that had the excursion
        cold_room = con.execute("SELECT location_id FROM quarantine_hold LIMIT 1").fetchone()[0]
        con.close()

        print(f"SQLite {sqlite3.sqlite_version}, Python {sys.version.split()[0]}, {os.cpu_count()} CPU threads")
        print(f"Base database: {movements:,} movements, {readings:,} sensor readings, built with "
              f"ingest.py --rebuild (all triggers installed)")
        print(f"Real write demand in the seeded data: {movements / days:,.0f} movements per day on average; "
              f"busiest minute: {busiest} movements; sensors: 1 reading per room every 5 minutes")
        print(f"Test load: 4 processes as fast as possible for {args.seconds:g} s per configuration "
              f"({len(pairs)} batch/room pairs in the normal zones)\n")

        runs = [run_config(base, tmp, cfg, args.seconds, pairs, cold_room) for cfg in CONFIGS]

    passed = []
    for run in runs:
        print(f"Configuration {run['tag']}: {run['label']} (journal_mode = {run['mode']})")
        print(f"  {'process':10s} {'attempts':>8s} {'ok':>7s} {'locked':>7s} {'locked %':>9s} "
              f"{'ok/s':>7s} {'p50 ms':>7s} {'p95 ms':>7s} {'max ms':>8s}")
        for role in ROLES:
            s = run["results"][role]
            share = 100 * s["locked"] / s["attempts"] if s["attempts"] else 0
            print(f"  {role:10s} {s['attempts']:>8,} {s['ok']:>7,} {s['locked']:>7,} {share:>8.1f}% "
                  f"{s['ok'] / args.seconds:>7,.0f} {pct(s['lat'], 50):>7.1f} {pct(s['lat'], 95):>7.1f} "
                  f"{max(s['lat'] or [float('nan')]):>8.1f}")
        for role in ROLES:
            for e in run["results"][role]["errors"]:
                print(f"    {role} error: {e}")
        lost = {r: (run["results"][r]["inserted"], run["found"][r]) for r in ("sensor", "receiving", "picker")}
        ok = (all(a == b for a, b in lost.values()) and run["negative"] == 0 and run["integrity"] == "ok"
              and run["holds"][0] == run["holds"][1] and all(run["results"][r]["other"] == 0 for r in ROLES))
        passed.append(ok)
        print(f"  committed rows reported / found in the database: "
              + ", ".join(f"{r} {a}/{b}" for r, (a, b) in lost.items()))
        print(f"  negative stock: {run['negative']}; integrity_check: {run['integrity']}; "
              f"quarantine holds before/after: {run['holds'][0]}/{run['holds'][1]}; "
              f"{'consistent' if ok else 'NOT CONSISTENT'}\n")

    print("Summary: 'database is locked' errors per configuration (all processes)")
    for run in runs:
        locked = sum(run["results"][r]["locked"] for r in ROLES)
        attempts = sum(run["results"][r]["attempts"] for r in ROLES)
        writes = sum(run["results"][r]["ok"] for r in ("sensor", "receiving", "picker"))
        print(f"  {run['tag']}  {run['label']:52s} locked {locked:>6,} of {attempts:>7,} "
              f"({100 * locked / attempts:5.1f}%), committed writes {writes / args.seconds:>6,.0f}/s")
    print(f"\nData consistent after every configuration: {all(passed)}")
    sys.exit(0 if all(passed) else 1)


if __name__ == "__main__":
    main()
