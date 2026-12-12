import sqlite3, sys

db = sys.argv[1] if len(sys.argv) > 1 else "scratch.db"
con = sqlite3.connect(db, isolation_level=None)

order_id = con.execute("SELECT order_id FROM customer_order WHERE status = 'created' LIMIT 1").fetchone()[0]
print(f"Using order {order_id} (status created)")

def change(new_status):
    con.execute("UPDATE customer_order SET status = ? WHERE order_id = ?", (new_status, order_id))

con.execute("BEGIN")
try:
    change("shipped")
    print("FAIL: created -> shipped was accepted")
except sqlite3.DatabaseError as e:
    print("OK, created -> shipped rejected:", e)
try:
    change("allocated")
    print("OK, created -> allocated accepted")
except sqlite3.DatabaseError as e:
    print("FAIL: created -> allocated rejected:", e)
try:
    change("created")
    print("FAIL: allocated -> created (backwards) was accepted")
except sqlite3.DatabaseError as e:
    print("OK, allocated -> created rejected:", e)
con.execute("ROLLBACK")