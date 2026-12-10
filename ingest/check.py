"""Evidence for T-07 and T-08: reproducible raw files and an idempotent ingestion.

Run from the repo root (add --full for the full dataset):
    uv run python ingest/check.py

1. Runs the generator twice and compares the fingerprints of data/raw/ (must be identical).
2. Loads data/raw/ into a fresh database with ingest.py, then a second time.
3. Compares every table of the ingested database with the generator's own shelfwise.db (must be equal).
   3b. Checks the cold chain on that normal build (T-28): the triggers are installed, the sensor file
   opens 11 holds (small) or 96 (full) with one audit row each, a second load changes nothing, and
   the first query shows the insulin shortage of 40 caused by the holds.
4. Loads a damaged copy of the files (one changed quantity, one bad number, one unknown batch,
   one re-sent movement) to show that changes are applied, bad rows are skipped and reported,
   and duplicates are absorbed.
"""
import csv
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
TABLES = ["product", "supplier", "location", "batch", "stock_movement", "sensor_reading",
          "customer", "customer_order", "order_line", "allocation"]
full = ["--full"] if "--full" in sys.argv else []


def run(*args) -> str:
    out = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    if out.returncode:
        sys.exit(out.stdout + out.stderr)
    return out.stdout


def section(title):
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")


section(f"1. Generator twice ({'full' if full else 'small'} dataset): are the raw files byte-identical?")
prints = []
for i in (1, 2):
    out = run("generator/generate.py", *full)
    prints.append(re.search(r"fingerprint of all raw files: (\w+)", out).group(1))
    print(f"run {i}: {prints[-1]}")
print(f"identical: {prints[0] == prints[1]}")
print("\nRaw files of run 2:")
print(out.split("\n\n")[0].split("\n", 1)[1])
gen_db = ROOT / "shelfwise.db"

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    db = tmp / "ingested.db"

    section("2a. ingest.py --rebuild (first load into an empty database)")
    out_a = run("ingest/ingest.py", "--rebuild", "--db", str(db))
    print(out_a)
    section("2b. ingest.py again (second load: every row must be absorbed)")
    out_b = run("ingest/ingest.py", "--db", str(db))
    print(out_b)

    section("3. Ingested database vs. the generator's shelfwise.db, table by table")
    con = sqlite3.connect(db)
    con.execute("ATTACH ? AS gen", (str(gen_db),))
    equal = True
    for t in TABLES:
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})") if r[1] != "movement_id"]
        c = ", ".join(cols)
        only_ing = con.execute(f"SELECT COUNT(*) FROM (SELECT {c} FROM main.{t} EXCEPT SELECT {c} FROM gen.{t})").fetchone()[0]
        only_gen = con.execute(f"SELECT COUNT(*) FROM (SELECT {c} FROM gen.{t} EXCEPT SELECT {c} FROM main.{t})").fetchone()[0]
        equal &= only_ing == only_gen == 0
        print(f"  {t:15s} only in ingested: {only_ing}   only in generator: {only_gen}")
    print(f"same content: {equal}")

    section("3b. Cold chain on the integrated build (T-28): holds, audit rows, first query")
    passed = []

    def verdict(label, actual, expected):
        passed.append(actual == expected)
        print(f"  {'PASS' if actual == expected else 'FAIL'} | {label}: {actual!r} (expected {expected!r})")

    expected_holds = 96 if full else 11
    triggers = sorted(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'"))
    print(f"  triggers installed: {', '.join(triggers)}")
    verdict("cold-chain triggers installed by --rebuild", "trg_sensor_excursion" in triggers, True)
    verdict("rejected rows, first and second load",
            ("Rejected rows: 0" in out_a, "Rejected rows: 0" in out_b), (True, True))
    verdict("open quarantine holds",
            con.execute("SELECT COUNT(*) FROM quarantine_hold WHERE to_ts IS NULL").fetchone()[0], expected_holds)
    verdict("holds with exactly one opening audit row", con.execute(
        """SELECT COUNT(*) FROM quarantine_hold AS h
           WHERE (SELECT COUNT(*) FROM audit_log AS a
                  WHERE a.table_name = 'quarantine_hold' AND a.record_id = h.hold_id
                    AND a.old_value IS NULL AND a.new_value = 'open') = 1""").fetchone()[0], expected_holds)
    cold = [line for line in (out_a + out_b).splitlines() if line.startswith("Cold chain:")]
    verdict("second load leaves the holds unchanged", len(cold) == 2 and cold[0] == cold[1], True)
    query = (ROOT / "queries" / "first-query.sql").read_text(encoding="utf-8-sig")

    def shortages(c):
        cur = c.execute(query, {"as_of_date": "2026-03-16"})
        names = [d[0] for d in cur.description]
        return sorted((r[names.index("product_id")], r[names.index("shortage_qty")]) for r in cur)
    gen_con = sqlite3.connect(gen_db)
    before, after = shortages(gen_con), shortages(con)
    gen_con.close()
    print(f"  first query, generator database (no holds): {before}")
    print(f"  first query, integrated build (with holds): {after}")
    verdict("insulin (product 1) short because of the holds",
            [row for row in after if row[0] == 1], [(1, 40)])
    verdict("integrity_check", con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
    print(f"cold chain on the normal build: {'all checks passed' if all(passed) else 'FAILED'}")
    con.close()

    section("4. Damaged copy of the raw files: change, bad rows and a duplicate")
    bad = tmp / "raw"
    shutil.copytree(RAW, bad)

    def edit(table, fn):
        path = bad / f"{table}.csv"
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        fn(rows)
        with open(path, "w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)

    def change_line(rows):                      # order 1, first line: quantity + 5
        rows[1][2] = str(int(rows[1][2]) + 5)
        print(f"  order_line.csv line 2: order {rows[1][0]}, product {rows[1][1]}: qty changed to {rows[1][2]}")

    def bad_movements(rows):
        first = rows[1]
        rows.append([first[0], first[1], "twelve", "receipt", "2026-03-15T09:00:00", "RCV-TEST-1"])
        rows.append(["99999", first[1], "10", "receipt", "2026-03-15T09:00:00", "RCV-TEST-2"])
        rows.append(list(first))
        print("  stock_movement.csv: + qty 'twelve' (not a number), + batch 99999 (does not exist), "
              f"+ {first[5]} sent again")
    edit("order_line", change_line)
    edit("stock_movement", bad_movements)
    print(run("ingest/ingest.py", "--db", str(db), "--raw", str(bad)))
