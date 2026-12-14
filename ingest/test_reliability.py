"""Evidence for T-35: damaged raw files are reported and never half-loaded.

Run from the repo root, after generator/generate.py has written data/raw/:
    uv run python ingest/test_reliability.py

Every case works on a copy of data/raw/ and on databases in a temporary folder, so the
repository's data/raw/ and shelfwise.db are never changed.

File-level damage (the run must stop and leave the database byte-for-byte unchanged):
  A. a missing file            B. a wrong header in the LAST file loaded
  C. bytes that are not UTF-8  D. an empty file
Row-level damage (the bad rows are skipped and written to the rejects file; everything else loads):
  E. six corrupt rows: too few fields, too many fields, a non-number, an unknown batch,
     an impossible timestamp, a non-number temperature
  F. a cut-off last line that still looks like a valid row
  G. recovery: loading the complete files afterwards stores the missing row, rejects 0
"""
import csv
import hashlib
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
results = []


def check(label, actual, expected):
    ok = actual == expected
    results.append(ok)
    print(f"  {'PASS' if ok else 'FAIL'} | {label}: {actual!r}" + ("" if ok else f" (expected {expected!r})"))


def ingest(raw, db, *extra):
    r = subprocess.run([sys.executable, "ingest/ingest.py", "--raw", str(raw), "--db", str(db),
                        "--rejects", str(db.with_suffix(".rejects.csv")), *extra],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return r.returncode, r.stdout + r.stderr


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def content(db):
    """Every table, without the two values that are not part of the data: the surrogate
    movement_id and the wall-clock time at which an audit row was written."""
    con = sqlite3.connect(db)
    out = {}
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"):
        cols = [c[1] for c in con.execute(f'PRAGMA table_info("{t}")') if c[1] not in ("movement_id", "change_ts")]
        out[t] = sorted(con.execute(f'SELECT {", ".join(cols)} FROM "{t}"').fetchall(), key=repr)
    con.close()
    return out


def copy_raw(tmp, name):
    folder = tmp / name
    shutil.copytree(RAW, folder)
    return folder


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def write_rows(path, data):
    with open(path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(data)


def rejects_of(db):
    with open(db.with_suffix(".rejects.csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


if not (RAW / "stock_movement.csv").exists():
    sys.exit("data/raw/ is missing: run uv run python generator/generate.py first")
print(f"SQLite {sqlite3.sqlite_version}; raw files: data/raw/ "
      f"({len(rows(RAW / 'stock_movement.csv')) - 1:,} movements)")

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)

    print("\nBaseline: complete files into a new database")
    base = tmp / "base.db"
    code, out = ingest(RAW, base, "--rebuild")
    check("exit code", code, 0)
    check("rejected rows", "Rejected rows: 0" in out, True)
    base_content, base_sha = content(base), sha(base)

    def file_level(case, raw, expected_message):
        print(f"\n{case}")
        for extra in ((), ("--rebuild",)):
            code, out = ingest(raw, base, *extra)
            how = "with --rebuild" if extra else "into the existing database"
            check(f"{how}: the run stops (exit code)", code, 1)
            check(f"{how}: message names the problem", expected_message in out, True)
            check(f"{how}: 'Nothing was loaded' is reported", "Nothing was loaded" in out, True)
            check(f"{how}: database file unchanged (SHA-256)", sha(base), base_sha)
        print("  message: " + out.strip().splitlines()[-1].strip())

    raw = copy_raw(tmp, "missing")
    (raw / "sensor_reading.csv").unlink()
    file_level("A. Missing file: sensor_reading.csv deleted", raw, "sensor_reading.csv: file is missing")

    raw = copy_raw(tmp, "header")
    data = rows(raw / "allocation.csv")
    data[0][0] = "order"                                     # renamed column in the last file loaded
    write_rows(raw / "allocation.csv", data)
    file_level("B. Wrong header in allocation.csv, the LAST file loaded (9 files before it are fine)",
               raw, "allocation.csv: header")

    raw = copy_raw(tmp, "encoding")
    blob = (raw / "order_line.csv").read_bytes()
    middle = blob.index(b"\n", len(blob) // 2) + 1
    (raw / "order_line.csv").write_bytes(blob[:middle] + b"\xff\xfe broken bytes\n" + blob[middle:])
    file_level("C. Bytes that are not UTF-8 in the middle of order_line.csv", raw,
               "order_line.csv: not valid UTF-8")

    raw = copy_raw(tmp, "empty")
    (raw / "customer.csv").write_bytes(b"")
    file_level("D. Empty customer.csv", raw, "customer.csv: file is empty")

    print("\nE. Six corrupt rows added in the middle of stock_movement.csv and sensor_reading.csv")
    raw = copy_raw(tmp, "corrupt")
    moves = rows(raw / "stock_movement.csv")
    first = moves[1]                                         # batch, location, qty, kind, ts, source_ref
    at = len(moves) // 2
    bad = [
        (first[:4], "fields, expected 6"),                                                 # too few fields
        (first[:5] + ["TEST-EXTRA", "surplus"], "fields, expected 6"),                     # too many fields
        ([first[0], first[1], "twelve", "receipt", first[4], "TEST-NAN"], "twelve"),       # not a number
        (["99999", first[1], "10", "receipt", first[4], "TEST-FK"], "FOREIGN KEY"),        # unknown batch
        ([first[0], first[1], "10", "receipt", "2026-13-45T99:00:00", "TEST-TS"], "CHECK"),  # impossible time
    ]
    moves[at:at] = [r for r, _ in bad]
    write_rows(raw / "stock_movement.csv", moves)
    readings = rows(raw / "sensor_reading.csv")
    readings.insert(10, [readings[1][0], "2026-03-20T00:00:00", "hot"])
    write_rows(raw / "sensor_reading.csv", readings)
    db = tmp / "corrupt.db"
    code, out = ingest(raw, db, "--rebuild")
    check("exit code (row problems do not stop the load)", code, 0)
    rej = rejects_of(db)
    got = sorted((r["file"], int(r["line"])) for r in rej)
    want = sorted([("stock_movement.csv", at + 1 + i) for i in range(len(bad))] + [("sensor_reading.csv", 11)])
    check("rejected rows: file and line of each", got, want)
    for (row, reason), r in zip(bad, [r for r in rej if r["file"] == "stock_movement.csv"]):
        check(f"line {r['line']} reason mentions '{reason}'", reason in r["reason"], True)
    check("sensor_reading.csv line 11 reason mentions 'hot'",
          "hot" in next(r["reason"] for r in rej if r["file"] == "sensor_reading.csv"), True)
    check("printed summary", "Rejected rows: 6" in out, True)
    check("every good row stored: database content equals the baseline", content(db) == base_content, True)
    print("  rejects file (data/rejects.csv format):")
    for r in rej:
        print(f"    {r['file']} line {r['line']}: {r['reason']} | {r['row']}")

    print("\nF. Cut-off last line: the end of stock_movement.csv is lost in the middle of the source_ref")
    raw = copy_raw(tmp, "cutoff")
    moves = rows(raw / "stock_movement.csv")
    # The generator data is pre-quarantine: it has picks from rooms that the sensor file later
    # puts under a hold (full dataset: OPK-02976-1037-07, hold on batch 1037 room 7 from 14 Mar).
    # A clean load accepts them because movements load before readings, but a pick re-sent after
    # the hold exists is refused by trg_no_held_pick, as it should be. So G could never recover
    # such a row. The cut row is the last pick that arrives only once and is not from a room
    # held in the baseline; it is moved to the end of the file. Moving a pick later can never
    # make stock negative, and the content comparison does not depend on row order. With the
    # small dataset this is the row that was last anyway (PCK-000571).
    con = sqlite3.connect(base)
    held = set(con.execute("SELECT batch_id, location_id FROM quarantine_hold WHERE to_ts IS NULL"))
    con.close()
    refs = {}
    for r in moves[1:]:
        refs[r[-1]] = refs.get(r[-1], 0) + 1
    cut_at = max(i for i, r in enumerate(moves) if i > 0 and r[3] == "pick" and refs[r[-1]] == 1
                 and (int(r[0]), int(r[1])) not in held)
    moves.append(moves.pop(cut_at))
    write_rows(raw / "stock_movement.csv", moves)
    blob = (raw / "stock_movement.csv").read_bytes()
    cut_blob = blob[:-4]                                     # drops the line break and 3 characters
    (raw / "stock_movement.csv").write_bytes(cut_blob)
    last_full = blob.rstrip(b"\n").rsplit(b"\n", 1)[1].decode()
    last_cut = cut_blob.rsplit(b"\n", 1)[1].decode()
    print(f"  last line sent:     {last_full}")
    print(f"  last line received: {last_cut}  (6 fields, looks valid)")
    db = tmp / "cutoff.db"
    code, out = ingest(raw, db, "--rebuild")
    check("exit code", code, 0)
    rej = rejects_of(db)
    check("rejected rows", [(r["file"], r["reason"]) for r in rej],
          [("stock_movement.csv", "cut-off last line (no line break at the end of the file)")])
    con = sqlite3.connect(db)
    ref_full, ref_cut = last_full.split(",")[-1], last_cut.split(",")[-1]
    check(f"cut source_ref '{ref_cut}' not stored",
          con.execute("SELECT COUNT(*) FROM stock_movement WHERE source_ref = ?", (ref_cut,)).fetchone()[0], 0)
    n = con.execute("SELECT COUNT(*) FROM stock_movement").fetchone()[0]
    check(f"'{ref_full}' not stored either (it was not received completely)",
          con.execute("SELECT COUNT(*) FROM stock_movement WHERE source_ref = ?", (ref_full,)).fetchone()[0], 0)
    con.close()
    check("movements stored: baseline minus the cut-off one", n, len(base_content["stock_movement"]) - 1)

    print("\nG. Recovery: the complete files arrive and are loaded into the same database")
    code, out = ingest(RAW, db)
    check("exit code", code, 0)
    check("rejected rows", "Rejected rows: 0" in out, True)
    con = sqlite3.connect(db)
    check(f"source_ref '{ref_full}' now stored once",
          con.execute("SELECT COUNT(*) FROM stock_movement WHERE source_ref = ?", (ref_full,)).fetchone()[0], 1)
    con.close()
    check("database content equals the baseline", content(db) == base_content, True)

print(f"\n{sum(results)} of {len(results)} checks passed: {'ALL PASSED' if all(results) else 'FAILED'}")
sys.exit(0 if all(results) else 1)
