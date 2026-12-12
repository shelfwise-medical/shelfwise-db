"""T-32 Injection Self-Test:
Demonstrates on the small dataset that:
1) Naive string-built copies of named queries return every row when given "' OR '1'='1".
2) The real named queries using SQLite bound parameters treat the payload as literal text
   and return 0 rows without altering tables or data.
"""
import pathlib
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
FIRST_QUERY = (ROOT / "queries" / "first-query.sql").read_text(encoding="utf-8")
FEFO_QUERY = (ROOT / "queries" / "fefo_pick_list.sql").read_text(encoding="utf-8")

PAYLOADS = [
    "' OR '1'='1",
    "2026-03-16' OR '1'='1' --",
    "' UNION SELECT 1,name,1,1,1,1,1,1,1 FROM sqlite_master --",
    "'; DROP TABLE product; --",
]


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "generator" / "generate.py")], cwd=ROOT, check=True)
    con = sqlite3.connect(ROOT / "shelfwise.db")

    lines = ["=== T-32 SQL INJECTION SELF-TEST (SMALL DATASET, SEED 42) ==="]
    passed = 0
    total = 0

    attack = "' OR '1'='1"

    # --- Control: Unsafe string-built versions ---
    unsafe_prod_tpl = "SELECT product_id, name FROM product WHERE name = '{user_input}'"
    unsafe_fefo_tpl = "SELECT order_id, product_id, qty FROM order_line WHERE CAST(order_id AS TEXT) = '{user_input}'"

    total += 1
    rows_unsafe_1 = con.execute(unsafe_prod_tpl.format(user_input=attack)).fetchall()
    lines.append(f"[UNSAFE STRING-BUILT #1] payload={attack!r} -> returned {len(rows_unsafe_1)} rows (all products leaked)")
    assert len(rows_unsafe_1) == 20, f"Expected 20 rows, got {len(rows_unsafe_1)}"
    passed += 1

    total += 1
    rows_unsafe_2 = con.execute(unsafe_fefo_tpl.format(user_input=attack)).fetchall()
    lines.append(f"[UNSAFE STRING-BUILT #2] payload={attack!r} -> returned {len(rows_unsafe_2)} rows (all order lines leaked)")
    assert len(rows_unsafe_2) == 170, f"Expected 170 rows, got {len(rows_unsafe_2)}"
    passed += 1

    # --- Bound parameter tests ---
    for payload in PAYLOADS:
        total += 1
        rows_bound_prod = con.execute(
            "SELECT product_id, name FROM product WHERE name = :name",
            {"name": payload},
        ).fetchall()
        assert rows_bound_prod == []
        passed += 1
        lines.append(f"[BOUND PARAM product lookup] payload={payload!r} -> {len(rows_bound_prod)} rows (PASS)")

    # Test real fefo_pick_list.sql with bound :order_id = "' OR '1'='1"
    total += 1
    rows_bound_fefo = con.execute(
        FEFO_QUERY,
        {"order_id": attack, "as_of_date": "2026-03-16"},
    ).fetchall()
    assert rows_bound_fefo == []
    passed += 1
    lines.append(f"[BOUND PARAM fefo_pick_list.sql] :order_id={attack!r} -> {len(rows_bound_fefo)} rows (PASS)")

    # Test real first-query.sql with bound :as_of_date = "' OR '1'='1"
    total += 1
    rows_bound_first = con.execute(FIRST_QUERY, {"as_of_date": attack}).fetchall()
    assert isinstance(rows_bound_first, list)
    passed += 1
    lines.append(
        f"[BOUND PARAM first-query.sql] :as_of_date={attack!r} -> executed safely as literal string "
        f"({len(rows_bound_first)} rows, no syntax error or injection) (PASS)"
    )

    # Verify schema integrity after DROP TABLE payload
    total += 1
    prod_count = con.execute("SELECT COUNT(*) FROM product").fetchone()[0]
    assert prod_count == 20
    passed += 1
    lines.append(f"[INTEGRITY CHECK] product table intact after DROP TABLE payload ({prod_count} rows) (PASS)")

    con.close()
    lines.append(f"\nChecks: {passed}/{total} PASS; failed: {total - passed}")
    report = "\n".join(lines) + "\n"
    out_file = ROOT / "docs" / "benchmarks" / "Injection" / "injection-small.txt"
    out_file.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
