import sqlite3, sys

db = sys.argv[1] if len(sys.argv) > 1 else "scratch.db"
con = sqlite3.connect(db, isolation_level=None)
# T-27: use the canonical trigger installed by schema/schema.sql.
con.execute("PRAGMA foreign_keys = ON")
if not con.execute("SELECT 1 FROM sqlite_master WHERE type = 'trigger' AND name = 'trg_no_negative_stock'").fetchone():
    con.close()
    sys.exit("Missing canonical trigger; rebuild the database from schema/schema.sql first.")

# Skip stock under an open quarantine hold: since T-28 the cold-chain trigger refuses
# any pick there, which would hide the negative-stock rule this test is about.
batch, loc, on_hand = con.execute(
    "SELECT m.batch_id, m.location_id, SUM(m.qty) FROM stock_movement AS m "
    "WHERE NOT EXISTS (SELECT 1 FROM quarantine_hold AS h WHERE h.batch_id = m.batch_id "
    "                  AND h.location_id = m.location_id AND h.to_ts IS NULL) "
    "GROUP BY m.batch_id, m.location_id HAVING SUM(m.qty) > 0 LIMIT 1").fetchone()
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
