# ShelfWise Medical
# T-17: Design B trigger correctness test
#
# Tests:
# 1. Stock receipt
# 2. Outgoing stock
# 3. Duplicate movement replay
# 4. Transaction rollback

import sqlite3
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / "benchmark_b.db"

con = sqlite3.connect(
    DB.as_uri() + "?mode=rw",
    uri=True
)

con.execute("PRAGMA foreign_keys = ON")

# Read the stored stock quantity.
def get_stock(batch_id, location_id):
    return con.execute("""
        SELECT on_hand_qty
        FROM stock_summary
        WHERE batch_id = ?
          AND location_id = ?
    """, (batch_id, location_id)).fetchone()[0]


# Calculate stock directly from the movement ledger.
def get_ledger_stock(batch_id, location_id):
    return con.execute("""
        SELECT SUM(qty)
        FROM stock_movement
        WHERE batch_id = ?
          AND location_id = ?
    """, (batch_id, location_id)).fetchone()[0]


# Verify both stock calculations.
def verify_stock(label, expected):
    stored = get_stock(batch_id, location_id)
    calculated = get_ledger_stock(batch_id, location_id)

    print(f"\n{label}")
    print(f"Expected stock: {expected}")
    print(f"Stored stock: {stored}")
    print(f"Calculated stock: {calculated}")

    assert stored == calculated == expected, label
    print("Result: PASS")


# Insert a movement with duplicate protection.
def insert_movement(qty, kind, source_ref):
    return con.execute("""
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
        ON CONFLICT(source_ref) DO NOTHING
    """, (
        batch_id,
        location_id,
        qty,
        kind,
        "2026-03-16T08:00:00",
        source_ref,
        0
    )).rowcount


try:
    # Begin a temporary transaction.
    con.execute("BEGIN IMMEDIATE")

    # Select an existing batch/location with enough stock.
    batch_id, location_id, initial_stock = con.execute("""
        SELECT batch_id, location_id, on_hand_qty
        FROM stock_summary
        WHERE on_hand_qty >= 10
        ORDER BY batch_id, location_id
        LIMIT 1
    """).fetchone()

    initial_count = con.execute("""
        SELECT COUNT(*) FROM stock_movement
    """).fetchone()[0]

    test_ref = "BENCHMARK-" + uuid4().hex

    print("T-17: Design B Trigger Test")
    print(f"Batch ID: {batch_id}")
    print(f"Location ID: {location_id}")
    print(f"Initial stock: {initial_stock}")

    # Test 1: Initial stock.
    verify_stock("TEST 1: Initial stock", initial_stock)

    # Test 2: Receive 20 units.
    assert insert_movement(
        20, "receipt", test_ref + "-IN"
    ) == 1

    verify_stock(
        "TEST 2: Stock receipt",
        initial_stock + 20
    )

    # Test 3: Pick 10 units.
    assert insert_movement(
        -10, "pick", test_ref + "-OUT"
    ) == 1

    verify_stock(
        "TEST 3: Outgoing stock",
        initial_stock + 10
    )

    # Test 4: Replay the same receipt.
    assert insert_movement(
        20, "receipt", test_ref + "-IN"
    ) == 0

    verify_stock(
        "TEST 4: Duplicate receipt",
        initial_stock + 10
    )

    # Confirm only two movements were inserted.
    movement_count = con.execute("""
        SELECT COUNT(*) FROM stock_movement
    """).fetchone()[0]

    assert movement_count == initial_count + 2

    # Test 5: Undo all temporary movements.
    con.rollback()

    verify_stock(
        "TEST 5: Transaction rollback",
        initial_stock
    )

    final_count = con.execute("""
        SELECT COUNT(*) FROM stock_movement
    """).fetchone()[0]

    assert final_count == initial_count

    print("\nOriginal movement count:", initial_count)
    print("Final movement count:", final_count)
    print("\nALL TRIGGER TESTS PASSED")

finally:
    # Protect the benchmark dataset even if a test fails.
    con.rollback()
    con.close()