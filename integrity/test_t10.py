import sqlite3, sys

db = sys.argv[1] if len(sys.argv) > 1 else "scratch.db"
con = sqlite3.connect(db, isolation_level=None)
# T-27: use the canonical trigger installed by schema/schema.sql.
con.execute("PRAGMA foreign_keys = ON")
if not con.execute("SELECT 1 FROM sqlite_master WHERE type = 'trigger' AND name = 'trg_no_negative_stock'").fetchone():
    con.close()
    sys.exit("Missing canonical trigger; rebuild the database from schema/schema.sql first.")

batch, loc, on_hand = con.execute(
    "SELECT batch_id, location_id, SUM(qty) FROM stock_movement "
    "GROUP BY batch_id, location_id HAVING SUM(qty) > 0 LIMIT 1").fetchone()
print(f"Using batch {batch}, location {loc}, on hand {on_hand}")

def pick(qty, ref):
    con.execute("INSERT INTO stock_movement (batch_id, location_id, qty, kind, ts, source_ref) "
                "VALUES (?, ?, ?, 'pick', '2026-03-16T08:00:00', ?)", (batch, loc, qty, ref))

con.execute("BEGIN")
try:
    pick(-(on_hand + 1), "test:t10:too-big")
    print("FAIL: too-big pick was accepted")
except sqlite3.DatabaseError as e:
    print("OK, rejected:", e)
try:
    pick(-on_hand, "test:t10:exact")
    print("OK, exact pick accepted")
except sqlite3.DatabaseError as e:
    print("FAIL: exact pick rejected:", e)
con.execute("ROLLBACK")
con.close()
