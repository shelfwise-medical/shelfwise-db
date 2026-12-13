"""Prepare shelfwise.db for the live presentation (see docs/playbook.md).

    uv run python demo/prepare.py            # first time: full dataset, about 1 minute
    uv run python demo/prepare.py --reset    # before every round: back to the start, 1 second

Stop Datasette (Ctrl+C) before running it: Windows cannot replace a database file that is open.

What the first run does:
1. Generates the full dataset (seed 42) in a work folder under data/demo/, so data/raw/ and the
   generator's own database are not touched.
2. Removes the cold room 2 readings from Saturday 14 March 03:00 onwards, so the database starts
   on the night of the incident, BEFORE the compressor fails. In the play, the sensor feed form
   sends those readings live and the excursion trigger opens the quarantine holds on screen.
3. Builds the database with ingest/ingest.py --rebuild (every trigger installed before the load).
4. Adds the four people of the story to the staff table (they sign their actions) and switches
   the file to WAL with the settings measured in T-34.
5. Keeps a copy as data/demo/start.db and copies it to shelfwise.db.

--reset only copies data/demo/start.db to shelfwise.db again, because every round writes into it.
"""
import argparse
import csv
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "data" / "demo"
START = DEMO / "start.db"
TARGET = ROOT / "shelfwise.db"
COLD_ROOM_2 = "Cold room 2"
CUT_FROM = "2026-03-14T03:00:00"
STAFF = [  # the cast of docs/story.md; staff 0 (sensor system) is created by the schema
    (1, "Leviscus", "planner"),
    (2, "Roberto", "quality"),
    (3, "Erick", "receiving"),
    (4, "Anshpreet", "picker"),
]


def run(*args, cwd=ROOT):
    result = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8")
    if result.returncode:
        sys.exit(f"failed: {' '.join(args)}\n{result.stdout}{result.stderr}")
    return result.stdout


def build():
    work = DEMO / "work"                         # a copy of the two files the generator needs
    raw = work / "data" / "raw"
    if DEMO.exists():
        shutil.rmtree(DEMO)
    for folder, name in (("generator", "generate.py"), ("schema", "schema.sql")):
        (work / folder).mkdir(parents=True)
        shutil.copy(ROOT / folder / name, work / folder / name)
    print("1. Generating the full dataset (seed 42) ...")
    run("generator/generate.py", "--full", cwd=work)

    rooms = {}
    with open(raw / "location.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rooms[row["name"]] = row["location_id"]
    room = rooms[COLD_ROOM_2]
    path = raw / "sensor_reading.csv"
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    header, body = rows[0], rows[1:]
    loc, ts = header.index("location_id"), header.index("ts")
    keep = [r for r in body if not (r[loc] == room and r[ts] >= CUT_FROM)]
    with open(path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *keep])
    print(f"2. Removed {len(body) - len(keep)} cold room 2 readings from {CUT_FROM} on "
          f"(the play sends them live)")

    print("3. Building the database with ingest.py --rebuild (about 30 seconds) ...")
    out = run("ingest/ingest.py", "--rebuild", "--raw", str(raw), "--db", str(START),
              "--rejects", str(DEMO / "rejects.csv"))
    for line in out.splitlines():
        if line.startswith(("Rejected rows:", "Cold chain:")):
            print("   " + line)

    con = sqlite3.connect(START)
    con.executemany("INSERT INTO staff (staff_id, name, role) VALUES (?, ?, ?)", STAFF)
    con.commit()
    mode = con.execute("PRAGMA journal_mode = WAL").fetchone()[0]
    holds = con.execute("SELECT COUNT(*) FROM quarantine_hold").fetchone()[0]
    con.close()
    print(f"4. Staff added: {', '.join(f'{n} ({r})' for _, n, r in STAFF)}; journal_mode = {mode}; "
          f"open holds before the play: {holds}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reset", action="store_true",
                        help="only copy the prepared start database to shelfwise.db")
    args = parser.parse_args()
    if not args.reset or not START.exists():
        build()
    for suffix in ("", "-wal", "-shm"):
        side = TARGET.with_name(TARGET.name + suffix)
        try:
            if side.exists():
                side.unlink()
        except PermissionError:
            sys.exit("shelfwise.db is open in another program (for example Datasette). "
                     "Stop it with Ctrl+C and run again.")
    shutil.copy(START, TARGET)
    print("shelfwise.db is ready for the play: Saturday 14 March, 03:00, before the compressor fails.")
    print("Start Datasette:")
    print("  uv run datasette shelfwise.db -m interface/metadata.yml --static assets:interface/static "
          "--host 127.0.0.1 --port 8001")


if __name__ == "__main__":
    main()
