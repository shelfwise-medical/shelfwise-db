"""T-31 Index Proof: EXPLAIN QUERY PLAN and 5 interleaved timings before vs. after
adding covering index ix_movement_batch_location_qty ON stock_movement(batch_id, location_id, qty).
"""
import pathlib
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
FIRST_QUERY = (ROOT / "queries" / "first-query.sql").read_text(encoding="utf-8")
INDEX_SQL = "CREATE INDEX ix_movement_batch_location_qty ON stock_movement(batch_id, location_id, qty);"
RUNS = 5
AS_OF = {"as_of_date": "2026-03-16"}


def explain(con: sqlite3.Connection) -> list[str]:
    rows = con.execute("EXPLAIN QUERY PLAN\n" + FIRST_QUERY, AS_OF).fetchall()
    return [f"  id={r[0]} parent={r[1]} detail={r[3]}" for r in rows]


def time_once(db_path: pathlib.Path) -> tuple[float, list[tuple]]:
    con = sqlite3.connect(db_path)
    try:
        t0 = time.perf_counter()
        rows = con.execute(FIRST_QUERY, AS_OF).fetchall()
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return dt_ms, rows
    finally:
        con.close()


def measure_write_cost(db_path: pathlib.Path) -> float:
    con = sqlite3.connect(db_path)
    try:
        b_id, loc_id = con.execute(
            "SELECT batch_id, location_id FROM stock_movement LIMIT 1"
        ).fetchone()
        con.execute("BEGIN")
        t0 = time.perf_counter()
        for i in range(5000):
            con.execute(
                "INSERT INTO stock_movement(batch_id, location_id, qty, kind, ts, source_ref) "
                "VALUES (?, ?, 1, 'adjustment', '2026-03-16T09:00:00', ?)",
                (b_id, loc_id, f"BENCH-W-{i}"),
            )
        dt_us = ((time.perf_counter() - t0) * 1_000_000.0) / 5000.0
        con.execute("ROLLBACK")
        return dt_us
    finally:
        con.close()


def main() -> None:
    # Ensure full dataset is built cleanly
    subprocess.run([sys.executable, str(ROOT / "generator" / "generate.py"), "--full"], cwd=ROOT, check=True)
    base_db = ROOT / "shelfwise.db"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        db_before = tmp_dir / "before.db"
        db_after = tmp_dir / "after.db"
        shutil.copy2(base_db, db_before)
        shutil.copy2(base_db, db_after)

        # Ensure baseline does not already have the new index
        con_b = sqlite3.connect(db_before)
        con_b.execute("DROP INDEX IF EXISTS ix_movement_batch_location_qty;")
        con_b.execute("VACUUM;")
        con_b.close()

        con_a = sqlite3.connect(db_after)
        con_a.execute("DROP INDEX IF EXISTS ix_movement_batch_location_qty;")
        con_a.execute(INDEX_SQL)
        con_a.execute("ANALYZE;")
        con_a.close()

        size_before = db_before.stat().st_size
        size_after = db_after.stat().st_size
        size_delta_mib = (size_after - size_before) / (1024 * 1024)

        con_b = sqlite3.connect(db_before)
        plan_before = explain(con_b)
        con_b.close()

        con_a = sqlite3.connect(db_after)
        plan_after = explain(con_a)
        con_a.close()

        # Warm-up
        _, rows_ref = time_once(db_before)
        _, rows_after_ref = time_once(db_after)
        assert rows_ref == rows_after_ref, "Mismatch between before and after query results!"

        times_before: list[float] = []
        times_after: list[float] = []
        for i in range(RUNS):
            if i % 2 == 0:
                tb, rb = time_once(db_before)
                ta, ra = time_once(db_after)
            else:
                ta, ra = time_once(db_after)
                tb, rb = time_once(db_before)
            assert rb == rows_ref and ra == rows_ref
            times_before.append(tb)
            times_after.append(ta)

        write_before_us = measure_write_cost(db_before)
        write_after_us = measure_write_cost(db_after)

        med_before = statistics.median(times_before)
        med_after = statistics.median(times_after)
        speedup = med_before / med_after

        lines = [
            "=== T-31 INDEX PROOF (FULL DATASET, SEED 42) ===",
            f"Index tested: {INDEX_SQL}",
            f"Query: queries/first-query.sql (as_of_date='2026-03-16')",
            f"Result rows identical before vs after: {len(rows_ref)} shortage products",
            f"Shortages: {[(r[0], r[-1]) for r in rows_ref]}",
            "",
            "--- EXPLAIN QUERY PLAN (BEFORE) ---",
            *plan_before,
            "",
            "--- EXPLAIN QUERY PLAN (AFTER) ---",
            *plan_after,
            "",
            "--- INTERLEAVED TIMINGS (5 RUNS, FULL DATASET) ---",
            f"Before runs (ms): {[round(x, 3) for x in times_before]}",
            f"Before median: {med_before:.3f} ms | min: {min(times_before):.3f} ms | max: {max(times_before):.3f} ms",
            f"After  runs (ms): {[round(x, 3) for x in times_after]}",
            f"After  median: {med_after:.3f} ms | min: {min(times_after):.3f} ms | max: {max(times_after):.3f} ms",
            f"Speedup (median): {speedup:.2f}x faster ({med_before:.2f} ms -> {med_after:.2f} ms)",
            "",
            "--- STORAGE & WRITE OVERHEAD ---",
            f"DB size before: {size_before:,} bytes | after: {size_after:,} bytes | delta: +{size_delta_mib:.2f} MiB",
            f"Insert cost (5,000 rows): {write_before_us:.2f} us/row before -> {write_after_us:.2f} us/row after (delta: +{write_after_us - write_before_us:.2f} us/row)",
        ]
        report = "\n".join(lines) + "\n"
        out_file = ROOT / "docs" / "benchmarks" / "IndexProof" / "index-proof-full.txt"
        out_file.write_text(report, encoding="utf-8")
        print(report)


if __name__ == "__main__":
    main()
