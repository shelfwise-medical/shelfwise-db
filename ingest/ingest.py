"""ShelfWise Medical: idempotent ingestion of the raw CSV files (T-08).

Run from the repo root, after the generator has written data/raw/:
    uv run python ingest/ingest.py --rebuild     # fresh shelfwise.db from the build files below, then load
    uv run python ingest/ingest.py               # load again into the existing database: nothing changes

Every value reaches SQLite as a bound parameter (never pasted into the SQL text), and every
INSERT is an UPSERT on the table's natural key, so running the script twice, or loading a
file that contains re-sent rows, never stores a row twice. A row that cannot be stored
(wrong type, missing value, unknown foreign key, failed CHECK) is skipped and reported,
instead of stopping the whole load.

A new database is built from BUILD_FILES, in that order (T-28): the schema with its own triggers
(T-10 negative stock, T-11 order status), then the cold-chain triggers (T-12/T-13). The cold-chain
triggers are installed before any row is loaded, so the sensor file opens the quarantine holds as
it loads, after the stock file. Each trigger is defined in exactly one of these files.

Reliability (T-35): every file is read and checked BEFORE anything is written. A missing file,
an empty file, a wrong header or bytes that are not UTF-8 stop the run with a message, and the
database is not touched (with --rebuild it is not even deleted). Problems inside a file are
row-level: a row with too few or too many fields, a wrong type, an unknown foreign key or a
failed CHECK is skipped, and so is a cut-off last line (the generator ends every line with a
line break, so a last line without one was not received completely, even if it looks valid).
Every skipped row is printed and written with its file, line and reason to data/rejects.csv.
"""
import argparse
import csv
import io
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_FILES = [ROOT / "schema" / "schema.sql", ROOT / "integrity" / "cold-chain.sql"]

# Load order follows the foreign keys: parents before children.
# For each table: the expected CSV columns, their Python types, and what happens on a conflict.
#  - Facts that are never edited (stock movements, sensor readings): DO NOTHING. The audit trail is
#    append-only, so a re-sent delivery or reading is absorbed, not overwritten.
#  - Master data (names, expiry dates, quantities): DO UPDATE, but only when a value really changed
#    (the WHERE clause), so a second run reports 0 updates.
#  - Workflow state (batch.status, customer_order.status and its cancellation columns) is only
#    set when a row is first inserted, never overwritten by a re-load: it belongs to the warehouse
#    and its triggers. A re-load must not undo a destruction or move an order back to 'created'.
#    Quarantine (schema v2) is a quarantine_hold row written by the excursion trigger, not a file.
TABLES = {
    "product": {
        "columns": {"product_id": int, "name": str, "cold_chain": int, "min_temp_c": float, "max_temp_c": float},
        "conflict": """ON CONFLICT(product_id) DO UPDATE SET name = excluded.name, cold_chain = excluded.cold_chain,
                       min_temp_c = excluded.min_temp_c, max_temp_c = excluded.max_temp_c
                       WHERE (product.name, product.cold_chain, product.min_temp_c, product.max_temp_c)
                       IS NOT (excluded.name, excluded.cold_chain, excluded.min_temp_c, excluded.max_temp_c)""",
    },
    "supplier": {
        "columns": {"supplier_id": int, "name": str},
        "conflict": "ON CONFLICT(supplier_id) DO UPDATE SET name = excluded.name WHERE supplier.name IS NOT excluded.name",
    },
    "location": {
        "columns": {"location_id": int, "name": str, "is_cold_room": int},
        "conflict": """ON CONFLICT(location_id) DO UPDATE SET name = excluded.name, is_cold_room = excluded.is_cold_room
                       WHERE (location.name, location.is_cold_room) IS NOT (excluded.name, excluded.is_cold_room)""",
    },
    "batch": {
        "columns": {"batch_id": int, "product_id": int, "supplier_id": int, "lot_no": str, "expiry_date": str,
                    "status": str},
        "conflict": """ON CONFLICT(batch_id) DO UPDATE SET lot_no = excluded.lot_no, expiry_date = excluded.expiry_date
                       WHERE (batch.lot_no, batch.expiry_date) IS NOT (excluded.lot_no, excluded.expiry_date)""",
    },
    "stock_movement": {
        "columns": {"batch_id": int, "location_id": int, "qty": int, "kind": str, "ts": str, "source_ref": str},
        "conflict": "ON CONFLICT(source_ref) DO NOTHING",
    },
    "sensor_reading": {
        "columns": {"location_id": int, "ts": str, "temp_c": float},
        "conflict": "ON CONFLICT(location_id, ts) DO NOTHING",
    },
    "customer": {
        "columns": {"customer_id": int, "name": str},
        "conflict": "ON CONFLICT(customer_id) DO UPDATE SET name = excluded.name WHERE customer.name IS NOT excluded.name",
    },
    "customer_order": {
        "columns": {"order_id": int, "customer_id": int, "status": str, "created_at": str,
                    "status_changed_at": str, "cancelled_at": str, "cancelled_by": int, "cancel_reason": str},
        "conflict": """ON CONFLICT(order_id) DO UPDATE SET customer_id = excluded.customer_id, created_at = excluded.created_at
                       WHERE (customer_order.customer_id, customer_order.created_at)
                       IS NOT (excluded.customer_id, excluded.created_at)""",
    },
    "order_line": {
        "columns": {"order_id": int, "product_id": int, "qty": int},
        "conflict": """ON CONFLICT(order_id, product_id) DO UPDATE SET qty = excluded.qty
                       WHERE order_line.qty IS NOT excluded.qty""",
    },
    "allocation": {
        "columns": {"order_id": int, "product_id": int, "batch_id": int, "qty": int},
        "conflict": """ON CONFLICT(order_id, product_id, batch_id) DO UPDATE SET qty = excluded.qty
                       WHERE allocation.qty IS NOT excluded.qty""",
    },
}


def convert(row: dict, columns: dict) -> dict:
    """CSV text -> typed values. An empty field is NULL; a value of the wrong type raises ValueError."""
    out = {}
    for col, typ in columns.items():
        text = row.get(col)
        if text is None:
            raise ValueError(f"missing column {col}")
        out[col] = None if text == "" else typ(text)
    return out


def read_file(table: str, path: Path, rejects: list) -> list:
    """Read and check one raw file without writing anything.

    Returns the rows as (line number, raw fields, row dict). A problem with the whole file raises
    ValueError; a problem with one row is added to rejects and the row is left out.
    """
    cols = list(TABLES[table]["columns"])
    if not path.exists():
        raise ValueError("file is missing (run generator/generate.py first)")
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError(f"not valid UTF-8 text (byte {e.start}); the file is damaged") from None
    if not text.strip():
        raise ValueError("file is empty")
    if not text.endswith("\n"):                         # cut-off last line: received incompletely
        cut = text.rfind("\n") + 1
        rejects.append((path.name, text.count("\n") + 1,
                        "cut-off last line (no line break at the end of the file)", text[cut:]))
        text = text[:cut]
    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader, None)
    if header != cols:
        raise ValueError(f"header {header} does not match the expected columns {cols}")
    rows = []
    for fields in reader:
        if len(fields) != len(cols):
            rejects.append((path.name, reader.line_num, f"{len(fields)} fields, expected {len(cols)}",
                            ",".join(fields)))
        else:
            rows.append((reader.line_num, fields, dict(zip(cols, fields))))
    return rows


def load_table(con: sqlite3.Connection, table: str, name: str, rows: list, rejects: list) -> dict:
    spec = TABLES[table]
    cols = list(spec["columns"])
    sql = (f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)}) "
           f"{spec['conflict']}")
    before = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    rejected_before = sum(1 for r in rejects if r[0] == name)   # rows read_file already left out
    changed = 0
    with con:                                           # one transaction per file
        for line, fields, row in rows:
            try:
                cur = con.execute(sql, convert(row, spec["columns"]))
                changed += cur.rowcount
            except (ValueError, sqlite3.IntegrityError) as e:
                rejects.append((name, line, str(e), ",".join(fields)))
    after = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    inserted = after - before
    rejected = sum(1 for r in rejects if r[0] == name)
    return {"read": len(rows) + rejected_before, "inserted": inserted, "updated": changed - inserted,
            "rejected": rejected, "rows": after}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "raw", help="folder with the CSV files")
    parser.add_argument("--db", type=Path, default=ROOT / "shelfwise.db", help="SQLite database file")
    parser.add_argument("--rebuild", action="store_true", help="delete the database and build it from the schema first")
    parser.add_argument("--rejects", type=Path, default=ROOT / "data" / "rejects.csv",
                        help="CSV file that receives every skipped row (file, line, reason, row)")
    args = parser.parse_args()

    # 1. Read and check every file first. Any file-level problem stops the run here, before the
    #    database is opened, so a load is never half done.
    rejects, files, problems = [], {}, []
    for table in TABLES:
        try:
            files[table] = read_file(table, args.raw / f"{table}.csv", rejects)
        except ValueError as e:
            problems.append(f"  {table}.csv: {e}")
    if problems:
        sys.exit("Nothing was loaded; the database was not changed. Problems in the raw files:\n"
                 + "\n".join(problems))

    if args.rebuild:
        try:
            args.db.unlink(missing_ok=True)
        except PermissionError:
            sys.exit(f"Nothing was loaded: {args.db.name} is open in another program (for example Datasette). "
                     "Close it and run again.")
    con = sqlite3.connect(args.db)
    con.execute("PRAGMA foreign_keys = ON")
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'product'").fetchone():
        for path in BUILD_FILES:
            con.executescript(path.read_text(encoding="utf-8-sig"))
        print(f"Built {args.db.name} from {' + '.join(p.relative_to(ROOT).as_posix() for p in BUILD_FILES)}")

    where = args.raw.relative_to(ROOT).as_posix() if args.raw.is_relative_to(ROOT) else f"{args.raw.name}/ (outside the repo)"
    print(f"Loading {where} into {args.db.name}\n")
    print(f"  {'table':15s} {'read':>8s} {'inserted':>9s} {'updated':>8s} {'absorbed':>9s} {'rejected':>9s} {'rows now':>9s}")
    for table in TABLES:
        r = load_table(con, table, f"{table}.csv", files[table], rejects)
        absorbed = r["read"] - r["inserted"] - r["updated"] - r["rejected"]
        print(f"  {table:15s} {r['read']:>8,} {r['inserted']:>9,} {r['updated']:>8,} {absorbed:>9,} "
              f"{r['rejected']:>9,} {r['rows']:>9,}")
    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    print(f"\nForeign key check: {len(fk)} problems")
    print(f"Rejected rows: {len(rejects)}")
    if con.execute("SELECT 1 FROM sqlite_master WHERE type = 'trigger' AND name = 'trg_sensor_excursion'").fetchone():
        holds, open_holds = con.execute(
            "SELECT COUNT(*), COUNT(*) FILTER (WHERE to_ts IS NULL) FROM quarantine_hold").fetchone()
        audits = con.execute("SELECT COUNT(*) FROM audit_log WHERE table_name = 'quarantine_hold'").fetchone()[0]
        print(f"Cold chain: {holds} quarantine holds ({open_holds} open), {audits} hold audit rows")
    else:
        print("Cold chain: triggers not installed in this database (rebuild it with --rebuild)")
    for name, line, reason, _ in rejects[:20]:
        print(f"  {name} line {line}: {reason}")
    if len(rejects) > 20:
        print(f"  ... and {len(rejects) - 20} more")
    args.rejects.parent.mkdir(parents=True, exist_ok=True)
    with open(args.rejects, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["file", "line", "reason", "row"])
        out.writerows(rejects)
    shown = args.rejects.relative_to(ROOT).as_posix() if args.rejects.is_relative_to(ROOT) else args.rejects.name
    print(f"Rejected rows written to {shown}")
    con.close()


if __name__ == "__main__":
    main()
