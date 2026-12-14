"""T-33: controlled final A/B stock-query benchmark for ShelfWise Medical.

Run from the repo root after building the full integrated seed-42 database.
Creates independent copies and evidence in a new timestamped folder.
Existing T-17 files, source database, schema and operational triggers are untouched.
Python standard library only.
"""
import argparse
import csv
import hashlib
import json
import platform
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from contextlib import closing
from datetime import datetime
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
RUNS = 5
WRITE_ROWS = 10_000
PARAMS = {"as_of_date": "2026-03-16"}
TS = "2026-03-16T08:00:00"
B_HEADER = "-- T-33: Design B; same T-29 decision as Design A, using stored physical balances.\n"
INSERT = """
INSERT INTO stock_movement
    (batch_id,location_id,qty,kind,ts,source_ref,created_by)
VALUES (?,?,?,?,?,?,?)
"""
LEDGER = """
SELECT batch_id, location_id, SUM(qty) AS on_hand_qty
FROM stock_movement GROUP BY batch_id, location_id
"""
SUMMARY = "SELECT batch_id, location_id, on_hand_qty FROM stock_summary"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def connect(path, readonly=False):
    # Missing files must not silently become empty databases.
    mode = "ro" if readonly else "rw"
    con = sqlite3.connect(path.resolve().as_uri() + "?mode=" + mode,
                          uri=True, timeout=5)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA busy_timeout = 5000")
    return con


def copy_database(source, target):
    require(not target.exists(), f"Refusing to overwrite {target}")
    with closing(connect(source, True)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def configure_writes(con):
    require(con.execute("PRAGMA journal_mode=WAL").fetchone()[0].lower() == "wal",
            "Could not enable WAL")
    con.execute("PRAGMA synchronous=FULL")
    # Explicitly keep auto-checkpoint out of the measured commit for both designs.
    con.execute("PRAGMA wal_autocheckpoint=0")


def query_pair():
    path_a = ROOT / "queries" / "first-query.sql"
    path_b = HERE / "benchmark_t33_query_b.sql"
    a = path_a.read_text(encoding="utf-8-sig")
    b = path_b.read_text(encoding="utf-8-sig")
    changes = [("SUM(sm.qty)", "SUM(sm.on_hand_qty)"),
               ("JOIN stock_movement AS sm", "JOIN stock_summary AS sm")]
    expected = a
    for old, new in changes:
        require(expected.count(old) == 1,
                "Design A changed: review Design B before measuring")
        expected = expected.replace(old, new)
    require(b.strip() == (B_HEADER + expected).strip(),
            "Design B is not the matching transformation of current first-query.sql. Review before measuring.")
    require("unsafe_reserved_qty" in a and "quarantine_hold" in a,
            "Design A does not contain the final stock rules")
    return {"A": a, "B": b}, {"A": sha(path_a), "B": sha(path_b)}


def one(con, sql, params=()):
    return con.execute(sql, params).fetchone()[0]


def stock(con, batch, location, design):
    if design == "B":
        return one(con, "SELECT on_hand_qty FROM stock_summary WHERE batch_id=? AND location_id=?",
                   (batch, location))
    return one(con, "SELECT COALESCE(SUM(qty),0) FROM stock_movement WHERE batch_id=? AND location_id=?",
               (batch, location))


def verify_summary(con):
    missing = one(con, f"SELECT COUNT(*) FROM ({LEDGER} EXCEPT {SUMMARY})")
    extra = one(con, f"SELECT COUNT(*) FROM ({SUMMARY} EXCEPT {LEDGER})")
    require((missing, extra) == (0, 0), f"Stock mismatch: {missing} missing/incorrect, {extra} unexpected")
    return missing, extra


def validate_source(source, rejects, sql):
    with rejects.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == ["file", "line", "reason", "row"], "Unexpected rejects CSV header")
        require(not list(reader), "Ingestion has rejected rows; inspect the rejects CSV first")
    with closing(connect(source, True)) as con:
        require(one(con, "PRAGMA integrity_check") == "ok", "Database integrity_check failed")
        require(not con.execute("PRAGMA foreign_key_check").fetchall(), "Foreign key violations")
        names = {r[0] for r in con.execute("SELECT name FROM sqlite_schema")}
        needed = {"ix_movement_batch_location_qty", "trg_no_negative_stock",
                  "trg_pick_order_check", "trg_pick_order_movements", "trg_cancel_restock",
                  "trg_sensor_excursion", "trg_no_held_pick", "trg_hold_open_audit"}
        require(needed <= names, f"Source missing final indexes/triggers: {sorted(needed-names)}")
        require("stock_summary" not in names, "Use the original integrated database, not Design B")
        counts = {table: one(con, f"SELECT COUNT(*) FROM {table}") for table in
                  ("stock_movement", "order_line", "sensor_reading", "allocation", "quarantine_hold")}
        open_holds = one(con, "SELECT COUNT(*) FROM quarantine_hold WHERE to_ts IS NULL")
        counts["open_holds"] = open_holds
        print("Source row counts:", json.dumps(counts))
        require(counts["stock_movement"] == 117993 and counts["sensor_reading"] == 64227
                and counts["order_line"] == 14755 and open_holds == 96,
                "Not the documented full integrated seed-42 snapshot; reconcile counts before timing")
        rows = con.execute(sql, PARAMS).fetchall()
        require(len(rows) == 17 and any(row[0] == 1 and row[-1] == 40 for row in rows),
                "Integrated shortage answer-key check failed (expected 17 rows and product 1 short 40)")
        print("Seed-42 integrated smoke check: PASS (17 shortage rows; product 1 short 40)")
        return counts


def build_designs(source, folder):
    paths = {d: folder / f"benchmark_t33_{d.lower()}.db" for d in ("A", "B")}
    for path in paths.values():
        copy_database(source, path)
    with closing(connect(paths["B"])) as con:
        con.executescript((HERE / "benchmark_design_b.sql").read_text(encoding="utf-8-sig"))
        print("Initial stored vs calculated stock:", verify_summary(con))
    for path in paths.values():
        with closing(connect(path)) as con:
            configure_writes(con)
            con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
    return paths


def equivalent(paths, sql):
    results = {}
    for d, path in paths.items():
        with closing(connect(path, True)) as con:
            results[d] = con.execute(sql[d], PARAMS).fetchall()
            require(one(con, "PRAGMA integrity_check") == "ok", f"{d}: integrity_check failed")
            require(not con.execute("PRAGMA foreign_key_check").fetchall(), f"{d}: foreign key violation")
            if d == "B":
                verify_summary(con)
    require(results["A"] == results["B"], "A/B shortage results differ")
    return results["A"]


def correctness_fixture(con, sql, design):
    """Use newly made products and rooms, in a rolled-back transaction.
    Manual hold tests query semantics; it is not a sensor-excursion test.
    """
    def new(sql, args):
        return con.execute(sql, args).lastrowid

    def movement(batch, loc, qty, kind, suffix, replay=False):
        return con.execute(INSERT + (" ON CONFLICT(source_ref) DO NOTHING" if replay else ""),
                           (batch, loc, qty, kind, TS, "T33-FIXTURE-" + suffix, 0)).rowcount

    def expect_rejection(action, message):
        try:
            action()
        except sqlite3.IntegrityError:
            return
        raise RuntimeError(message)

    def check(batch, loc, expected):
        require(stock(con, batch, loc, design) == expected, f"{design}: wrong stock balance")
        if design == "B":
            verify_summary(con)

    def product_row(pid):
        return next((r for r in con.execute(sql, PARAMS) if r[0] == pid), None)

    con.execute("BEGIN IMMEDIATE")
    original = one(con, "SELECT COUNT(*) FROM stock_movement")
    try:
        supplier = new("INSERT INTO supplier(name) VALUES (?)", ("T33 fixture supplier",))
        customer = new("INSERT INTO customer(name) VALUES (?)", ("T33 fixture customer",))
        room1 = new("INSERT INTO location(name,is_cold_room) VALUES (?,1)", ("T33 healthy room",))
        room2 = new("INSERT INTO location(name,is_cold_room) VALUES (?,1)", ("T33 held room",))

        def batch_product(label, expiry="2026-08-01"):
            pid = new("INSERT INTO product(name,cold_chain,min_temp_c,max_temp_c) VALUES (?,1,2,8)",
                      ("T33 " + label,))
            bid = new("INSERT INTO batch(product_id,supplier_id,lot_no,expiry_date) VALUES (?,?,?,?)",
                      (pid, supplier, "T33-" + label, expiry))
            return pid, bid

        def order(pid, quantity, bid=None, allocated=None):
            oid = new("INSERT INTO customer_order(customer_id,status,created_at,status_changed_at) VALUES (?,?,?,?)",
                      (customer, "allocated" if bid is not None else "created", TS, TS))
            con.execute("INSERT INTO order_line VALUES (?,?,?)", (oid, pid, quantity))
            if bid is not None:
                con.execute("INSERT INTO allocation(order_id,product_id,batch_id,qty) VALUES (?,?,?,?)",
                            (oid, pid, bid, allocated))
            return oid

        pid, batch = batch_product("partial-hold")
        movement(batch, room1, 30, "receipt", "safe")
        movement(batch, room2, 70, "receipt", "held")
        con.execute("INSERT INTO quarantine_hold(batch_id,location_id,from_ts,reason) VALUES (?,?,?,?)",
                    (batch, room2, "2026-03-15T08:00:00", "T33 manual test hold"))
        partial = order(pid, 100, batch, 50)
        order(pid, 50)
        row = product_row(pid)
        require(row is not None and row[3:] == (30, 30, 0, 100, 20, 120),
                f"{design}: room quarantine/reservation cap/partial demand mismatch: {row}")
        check(batch, room1, 30)
        check(batch, room2, 70)
        before = one(con, "SELECT COUNT(*) FROM stock_movement")
        expect_rejection(lambda: con.execute("UPDATE customer_order SET status='picked',status_changed_at=? WHERE order_id=?",
                                             (TS, partial)), "Partial order incorrectly picked")
        require(one(con, "SELECT status FROM customer_order WHERE order_id=?", (partial,)) == "allocated"
                and one(con, "SELECT COUNT(*) FROM stock_movement") == before,
                "Failed pick changed order or movement ledger")
        print(f"{design}: room hold + cap (30/50/20) + partial demand + rejected partial pick: PASS")

        # All-held case: fixed on 14 Dec (T-29), the reservation now counts as shortage.
        held_pid, held_batch = batch_product("all-held")
        movement(held_batch, room2, 10, "receipt", "all-held")
        con.execute("INSERT INTO quarantine_hold(batch_id,location_id,from_ts,reason) VALUES (?,?,?,?)",
                    (held_batch, room2, "2026-03-15T08:00:00", "T33 all-held test"))
        held_order = order(held_pid, 8, held_batch, 8)
        held_row = product_row(held_pid)
        require(held_row is not None and held_row[3:] == (0, 0, 0, 0, 8, 8),
                f"{design}: all-held reservation is not counted as shortage: {held_row}")
        before = one(con, "SELECT COUNT(*) FROM stock_movement")
        expect_rejection(lambda: con.execute("UPDATE customer_order SET status='picked',status_changed_at=? WHERE order_id=?",
                                             (TS, held_order)), "Held order incorrectly picked")
        require(one(con, "SELECT status FROM customer_order WHERE order_id=?", (held_order,)) == "allocated"
                and one(con, "SELECT COUNT(*) FROM stock_movement") == before,
                "Failed held pick changed status or ledger")
        print(f"{design}: all-held reservation counted as shortage (T-29, 14 Dec); held pick refused: PASS")

        exp_pid, exp_batch = batch_product("expiry-boundary", "2026-03-16")
        movement(exp_batch, room1, 100, "receipt", "expired")
        order(exp_pid, 15)
        row = product_row(exp_pid)
        require(row is not None and row[3:] == (0, 0, 0, 15, 0, 15), "Expiry boundary failed")
        print(f"{design}: strict expiry boundary: PASS")

        pick_pid, pick_batch = batch_product("picking")
        movement(pick_batch, room1, 100, "receipt", "pick-start")
        check(pick_batch, room1, 100)
        movement(pick_batch, room1, 20, "receipt", "receipt")
        check(pick_batch, room1, 120)
        require(movement(pick_batch, room1, 20, "receipt", "receipt", replay=True) == 0,
                "Duplicate receipt inserted")
        check(pick_batch, room1, 120)
        expect_rejection(lambda: movement(pick_batch, room1, -121, "pick", "too-much"),
                         "Negative stock accepted")
        check(pick_batch, room1, 120)
        oid = order(pick_pid, 10, pick_batch, 10)
        con.execute("UPDATE customer_order SET status='picked',status_changed_at=? WHERE order_id=?", (TS, oid))
        check(pick_batch, room1, 110)
        con.execute("UPDATE customer_order SET status='cancelled',cancelled_at=?,cancelled_by=0,"
                    "cancel_reason='T33 fixture',status_changed_at=? WHERE order_id=?", (TS, TS, oid))
        check(pick_batch, room1, 120)
        print(f"{design}: receipts, replay, negative rejection, atomic pick and cancellation: PASS")
    finally:
        con.rollback()
    require(one(con, "SELECT COUNT(*) FROM stock_movement") == original, "Fixture rollback changed movement count")
    if design == "B":
        verify_summary(con)
    print(f"{design}: full fixture rollback: PASS")


def run_fixtures(paths, sql):
    # Fixtures are separate from the timed databases and never persist.
    for d, path in paths.items():
        with closing(connect(path, True)) as src, closing(sqlite3.connect(":memory:")) as con:
            src.backup(con)
            con.execute("PRAGMA foreign_keys=ON")
            correctness_fixture(con, sql[d], d)


def alternating(run):
    return ("A", "B") if run % 2 == 0 else ("B", "A")


def measure_reads(paths, sql):
    results = {"A": [], "B": []}
    with closing(connect(paths["A"], True)) as a, closing(connect(paths["B"], True)) as b:
        cons = {"A": a, "B": b}
        for d in cons:
            cons[d].execute(sql[d], PARAMS).fetchall()  # one untimed warm-up each
        for i in range(RUNS):
            for d in alternating(i):
                start = perf_counter()
                cons[d].execute(sql[d], PARAMS).fetchall()
                ms = (perf_counter() - start) * 1000
                results[d].append(ms)
                print(f"Read {d}, run {i+1}: {ms:.3f} ms")
    return results


def prepare_movements(path):
    with closing(connect(path, True)) as con:
        # Same +1 receipt workload as T-17, but only eligible batch-room pairs.
        groups = con.execute("""
            SELECT DISTINCT sm.batch_id, sm.location_id
            FROM stock_movement sm JOIN batch b ON sm.batch_id=b.batch_id
            WHERE b.status='released' AND b.expiry_date > :as_of_date
              AND NOT EXISTS (SELECT 1 FROM quarantine_hold h
                              WHERE h.batch_id=sm.batch_id AND h.location_id=sm.location_id
                                AND h.to_ts IS NULL)
            ORDER BY sm.batch_id, sm.location_id
        """, PARAMS).fetchall()
        require(groups, "No eligible batch/location pairs for receipt workload")
        print("Eligible batch/location pairs for receipt workload:", len(groups))
    return [(*groups[i % len(groups)], 1, "receipt", TS, f"T33-BENCHMARK-{i}", 0)
            for i in range(WRITE_ROWS)]


def measure_write(source, design, movements, sql):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "write_test.db"
        copy_database(source, path)
        with closing(connect(path)) as con:
            configure_writes(con)
            before = one(con, "SELECT COUNT(*) FROM stock_movement")
            start = perf_counter()
            con.execute("BEGIN IMMEDIATE")
            con.executemany(INSERT, movements)
            con.commit()
            ms = (perf_counter() - start) * 1000
            require(one(con, "SELECT COUNT(*) FROM stock_movement") - before == len(movements),
                    "Not all receipt rows were inserted")
            if design == "B":
                verify_summary(con)
            # Checkpoint outside timing, report the measurement boundary explicitly.
            con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
            return ms, con.execute(sql, PARAMS).fetchall()


def measure_writes(paths, sql):
    movements = prepare_movements(paths["A"])
    results = {"A": [], "B": []}
    for d in paths:
        measure_write(paths[d], d, movements, sql[d])  # untimed warm-up, fresh copies
    for i in range(RUNS):
        post_write = {}
        for d in alternating(i):
            ms, post_write[d] = measure_write(paths[d], d, movements, sql[d])
            results[d].append(ms)
            print(f"Write {d}, run {i+1}: {ms:.3f} ms")
        require(post_write["A"] == post_write["B"], f"Post-write A/B query mismatch in run {i+1}")
    print("A/B shortage equivalence after every measured receipt workload: PASS")
    return results


def storage(path):
    with closing(connect(path, True)) as con:
        size = one(con, "PRAGMA page_size") * one(con, "PRAGMA page_count")
        breakdown = {}
        try:
            breakdown = dict(con.execute("SELECT name,SUM(pgsize) FROM dbstat GROUP BY name ORDER BY 2 DESC"))
        except sqlite3.OperationalError:
            print("dbstat unavailable; allocated page totals retained")
        print(f"{path.name}: {size:,} bytes; {size/1024**2:.4f} MiB")
        for name, amount in breakdown.items():
            print(f"  {name}: {amount} bytes")
        return {"allocated_bytes": size, "allocated_mib": size/1024**2, "objects": breakdown}


def stats(label, values):
    print(f"\n{label}")
    result = {d: {"runs_ms": v, "median_ms": statistics.median(v),
                  "min_ms": min(v), "max_ms": max(v), "range_ms": max(v)-min(v)}
              for d, v in values.items()}
    for d, s in result.items():
        print(f"{d}: median {s['median_ms']:.3f}, min {s['min_ms']:.3f}, max {s['max_ms']:.3f}, range {s['range_ms']:.3f} ms")
    ratio = result["B"]["median_ms"] / result["A"]["median_ms"]
    print(f"B relative to A: {ratio*100:.2f}%; change {(ratio-1)*100:+.2f}%")
    return result, ratio


def git_head():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.SubprocessError):
        return "unavailable"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "benchmark_t33_source.db")
    parser.add_argument("--rejects", type=Path, default=ROOT / "benchmark_t33_rejects.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "benchmark_t33_runs")
    args = parser.parse_args()
    sql, hashes = query_pair()
    print("T-33: FINAL integrated benchmark (room holds + T-29 + T-31)")
    print("Git HEAD:", git_head())
    print("Platform:", platform.platform(), "| Python:", sys.version, "| SQLite:", sqlite3.sqlite_version)
    print("Processor:", platform.processor())
    print("Reference date:", PARAMS["as_of_date"], "| Runs per design:", RUNS, "| Receipt rows:", WRITE_ROWS)
    print("Both designs: WAL, busy_timeout=5000, synchronous=FULL, BEGIN IMMEDIATE")
    print("Timed write includes INSERT + COMMIT; copying, validation and checkpoint excluded.")
    print("Query hashes:", json.dumps(hashes))
    print("Source:", args.source.name)
    build_hashes = {str(path.relative_to(ROOT)): sha(path) for path in
                    (ROOT / "schema/schema.sql", ROOT / "integrity/cold-chain.sql")}
    print("Build file hashes:", json.dumps(build_hashes))
    print("Source DB SHA256:", sha(args.source))
    counts = validate_source(args.source, args.rejects, sql["A"])
    folder = args.output_dir / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder.mkdir(parents=True, exist_ok=False)
    paths = build_designs(args.source, folder)
    rows = equivalent(paths, sql)
    print("Exact A/B query equivalence: PASS; shortage rows:", len(rows))
    print("Shortage answer pairs:", [(r[0], r[-1]) for r in rows])
    with (folder / "shortages.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id","product_name","cold_chain","eligible_stock_qty","allocated_qty",
                         "safe_available_qty","outstanding_demand_qty","unsafe_reserved_qty","shortage_qty"])
        writer.writerows(rows)
    run_fixtures(paths, sql)
    plan_lines = []
    for d, path in paths.items():
        with closing(connect(path, True)) as con:
            plan_lines.append(f"Design {d}")
            plan_lines.extend(str(row) for row in con.execute("EXPLAIN QUERY PLAN " + sql[d], PARAMS))
    (folder / "query_plans.txt").write_text("\n".join(plan_lines)+"\n", encoding="utf-8")
    print("Query plans saved.")
    print("\n--- READ PERFORMANCE ---")
    reads = measure_reads(paths, sql)
    print("\n--- WRITE PERFORMANCE ---")
    writes = measure_writes(paths, sql)
    print("\n--- STORAGE (initial checkpointed databases) ---")
    storage_info = {d: storage(path) for d, path in paths.items()}
    read_stats, read_ratio = stats("READ", reads)
    write_stats, write_ratio = stats("WRITE", writes)
    storage_ratio = storage_info["B"]["allocated_bytes"] / storage_info["A"]["allocated_bytes"]
    print("\nPREDICTION (B relative to A=100%) vs ACTUAL")
    for label, predicted, ratio in (("Read", 50, read_ratio), ("Write", 120, write_ratio),
                                    ("Storage", 105, storage_ratio)):
        print(f"{label}: predicted {predicted}%; actual {ratio*100:.2f}%; change {(ratio-1)*100:+.2f}%")
    print(f"Read speedup: {1/read_ratio:.2f}x")
    print(f"Additional write time per 10,000 receipts: {write_stats['B']['median_ms']-write_stats['A']['median_ms']:.3f} ms")
    print("Reservations on batches whose rooms are all held count as shortage (T-29, fixed 14 Dec).")
    require(equivalent(paths, sql) == rows, "Timed source copies changed")
    receipt = {"git_head": git_head(), "python": sys.version, "sqlite": sqlite3.sqlite_version,
               "platform": platform.platform(), "processor": platform.processor(), "query_sha256": hashes,
               "build_sha256": build_hashes, "source_sha256": sha(args.source),
               "reference_date": PARAMS["as_of_date"], "counts": counts, "runs": RUNS,
               "write_rows": WRITE_ROWS, "read": read_stats, "write": write_stats, "storage": storage_info,
               "relative_b_percent": {"read": read_ratio*100, "write": write_ratio*100, "storage": storage_ratio*100},
               "shortage_rows": len(rows), "correctness": "PASS"}
    (folder / "benchmark_t33_results.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    print("T-33 BENCHMARK COMPLETED")
    print("Output folder:", folder)


if __name__ == "__main__":
    main()
