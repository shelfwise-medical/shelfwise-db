# ShelfWise Medical
# T-17: Design A vs Design B performance benchmark

import sqlite3
import statistics
import tempfile
import platform
import sys
import hashlib

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[3]

DB_A = ROOT / "benchmark_a.db"
DB_B = ROOT / "benchmark_b.db"

QUERY_A = ROOT / "queries/first-query.sql"
QUERY_B = ROOT / "docs" / "benchmarks" / "Implementation" / "benchmark_query_b.sql"

RUNS = 5
WRITE_ROWS = 10000
PARAMS = {"as_of_date": "2026-03-16"}

SQL_A = QUERY_A.read_text(encoding="utf-8")
SQL_B = QUERY_B.read_text(encoding="utf-8")


# --------------------------------------------------
# 1. Database connection
# --------------------------------------------------

def connect_readonly(path):
    con = sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True
    )
    con.execute("PRAGMA foreign_keys = ON")
    return con


# --------------------------------------------------
# 2. Create temporary database copies
# --------------------------------------------------

def copy_database(source, destination):
    src = connect_readonly(source)
    dst = sqlite3.connect(destination)

    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


# --------------------------------------------------
# 3. Verify query correctness
# --------------------------------------------------

def verify_queries():
    a = connect_readonly(DB_A)
    b = connect_readonly(DB_B)

    try:
        result_a = a.execute(
            SQL_A, PARAMS
        ).fetchall()

        result_b = b.execute(
            SQL_B, PARAMS
        ).fetchall()

        assert result_a == result_b, (
            "Shortage query results differ!"
        )

        print("Query equivalence: PASS")
        print("Shortage rows:", len(result_a))

    finally:
        a.close()
        b.close()


# --------------------------------------------------
# 4. Read performance
# --------------------------------------------------

def measure_reads():
    a = connect_readonly(DB_A)
    b = connect_readonly(DB_B)

    results = {"A": [], "B": []}

    designs = {
        "A": (a, SQL_A),
        "B": (b, SQL_B)
    }

    try:
        # Warm-up runs (not measured).
        a.execute(SQL_A, PARAMS).fetchall()
        b.execute(SQL_B, PARAMS).fetchall()

        for run in range(RUNS):

            # Alternate execution order.
            order = (
                ("A", "B")
                if run % 2 == 0
                else ("B", "A")
            )

            for design in order:
                con, sql = designs[design]

                start = perf_counter()
                con.execute(sql, PARAMS).fetchall()
                elapsed = (perf_counter() - start) * 1000

                results[design].append(elapsed)

                print(
                    f"Read {design}, run {run + 1}: "
                    f"{elapsed:.3f} ms"
                )

    finally:
        a.close()
        b.close()

    return results


# --------------------------------------------------
# 5. Prepare identical write workload
# --------------------------------------------------

def prepare_movements():
    con = connect_readonly(DB_A)

    try:
        groups = con.execute("""
            SELECT DISTINCT batch_id, location_id
            FROM stock_movement
            ORDER BY batch_id, location_id
        """).fetchall()

        movements = []

        for i in range(WRITE_ROWS):
            batch_id, location_id = groups[
                i % len(groups)
            ]

            movements.append((
                batch_id,
                location_id,
                1,
                "receipt",
                "2026-03-16T08:00:00",
                f"T17-BENCHMARK-{i}",
                0
            ))

        return movements

    finally:
        con.close()


# --------------------------------------------------
# 6. Write performance
# --------------------------------------------------

def measure_write(source, movements):
    with tempfile.TemporaryDirectory() as folder:

        temp_db = Path(folder) / "write_test.db"

        # Copying is excluded from measurement.
        copy_database(source, temp_db)

        con = sqlite3.connect(temp_db)
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA journal_mode = DELETE")
        con.execute("PRAGMA synchronous = FULL")

        try:
            before = con.execute("""
                SELECT COUNT(*) FROM stock_movement
            """).fetchone()[0]

            # Measure insertion and transaction commit.
            start = perf_counter()

            con.execute("BEGIN IMMEDIATE")

            con.executemany("""
                INSERT INTO stock_movement (
                    batch_id,
                    location_id,
                    qty,
                    kind,
                    ts,
                    source_ref,
                    created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, movements)

            con.commit()

            elapsed = (perf_counter() - start) * 1000

            # Verify inserted movement count.
            after = con.execute("""
                SELECT COUNT(*) FROM stock_movement
            """).fetchone()[0]

            assert after - before == WRITE_ROWS

            # Verify Design B summary after bulk writes.
            if source == DB_B:
                ledger = con.execute("""
                    SELECT batch_id, location_id, SUM(qty)
                    FROM stock_movement
                    GROUP BY batch_id, location_id
                """).fetchall()

                summary = con.execute("""
                    SELECT batch_id, location_id, on_hand_qty
                    FROM stock_summary
                """).fetchall()

                assert set(ledger) == set(summary)

            return elapsed

        finally:
            con.close()


def measure_writes():
    movements = prepare_movements()
    results = {"A": [], "B": []}

    databases = {"A": DB_A, "B": DB_B}

    # Warm-up writes on disposable copies.
    measure_write(DB_A, movements)
    measure_write(DB_B, movements)

    for run in range(RUNS):

        order = (
            ("A", "B")
            if run % 2 == 0
            else ("B", "A")
        )

        for design in order:
            elapsed = measure_write(
                databases[design],
                movements
            )

            results[design].append(elapsed)

            print(
                f"Write {design}, run {run + 1}: "
                f"{elapsed:.3f} ms"
            )

    return results


# --------------------------------------------------
# 7. Storage measurement
# --------------------------------------------------

def measure_storage(path):
    con = connect_readonly(path)

    try:
        page_count = con.execute(
            "PRAGMA page_count"
        ).fetchone()[0]

        page_size = con.execute(
            "PRAGMA page_size"
        ).fetchone()[0]

        size = page_count * page_size

        print("Database:", path.name)
        print("Allocated bytes:", size)
        print("Allocated MiB:", round(size / 1024**2, 4))

        # Table and index storage breakdown.
        try:
            rows = con.execute("""
                SELECT name, SUM(pgsize) AS bytes
                FROM dbstat
                GROUP BY name
                ORDER BY bytes DESC
            """).fetchall()

            for name, size_bytes in rows:
                print(f"  {name}: {size_bytes} bytes")

        except sqlite3.OperationalError:
            print("dbstat unavailable; using page totals.")

        return size

    finally:
        con.close()


# --------------------------------------------------
# 8. Statistical results
# --------------------------------------------------

def report_statistics(label, results):
    print(f"\n{label}")

    for design, values in results.items():

        median = statistics.median(values)
        minimum = min(values)
        maximum = max(values)

        print(f"\nDesign {design}")
        print(f"Median: {median:.3f} ms")
        print(f"Minimum: {minimum:.3f} ms")
        print(f"Maximum: {maximum:.3f} ms")
        print(f"Range: {maximum - minimum:.3f} ms")

    a = statistics.median(results["A"])
    b = statistics.median(results["B"])

    print(f"\nDesign A baseline: 100%")
    print(f"Design B relative time: {b / a * 100:.2f}%")
    print(f"Time change: {(b / a - 1) * 100:+.2f}%")

    return a, b


# --------------------------------------------------
# 9. Execute benchmark
# --------------------------------------------------

def main():

    print("T-17: ShelfWise Medical Benchmark")
    print("PRELIMINARY - before location-level quarantine")
    print("Operating system:", platform.platform())
    print("Python:", sys.version)
    print("SQLite:", sqlite3.sqlite_version)
    print("Processor:", platform.processor())
    print("Runs per design:", RUNS)
    print("Write rows per run:", WRITE_ROWS)
    print("Reference date:", PARAMS["as_of_date"])

    print("Query A SHA256:",
          hashlib.sha256(QUERY_A.read_bytes()).hexdigest())

    print("Query B SHA256:",
          hashlib.sha256(QUERY_B.read_bytes()).hexdigest())

    print("\n--- CORRECTNESS ---")
    verify_queries()

    print("\n--- READ PERFORMANCE ---")
    reads = measure_reads()

    print("\n--- WRITE PERFORMANCE ---")
    writes = measure_writes()

    print("\n--- STORAGE ---")
    storage_a = measure_storage(DB_A)
    storage_b = measure_storage(DB_B)

    print("\n--- STATISTICAL RESULTS ---")

    read_a, read_b = report_statistics(
        "READ PERFORMANCE", reads
    )

    write_a, write_b = report_statistics(
        "WRITE PERFORMANCE", writes
    )

    print("\n--- PREDICTION VS ACTUAL ---")

    print(
        f"Read: predicted 50%, "
        f"actual {read_b / read_a * 100:.2f}%"
    )

    print(
        f"Write: predicted 120%, "
        f"actual {write_b / write_a * 100:.2f}%"
    )

    print(
        f"Storage: predicted 105%, "
        f"actual {storage_b / storage_a * 100:.2f}%"
    )

    print("\nBENCHMARK COMPLETED")


if __name__ == "__main__":
    main()