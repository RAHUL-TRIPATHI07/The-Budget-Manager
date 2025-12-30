# add_column.py
import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(__file__), "budget.db")
print("Using DB:", DB_PATH)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transaction';")
if not cur.fetchone():
    print("Table 'transaction' does not exist. Run create_db.py first.")
else:
    cur.execute("PRAGMA table_info('transaction')")
    cols = [r[1] for r in cur.fetchall()]
    print("Existing columns:", cols)

    if "provider_txn_id" in cols:
        print("provider_txn_id already exists. Nothing to do.")
    else:
        print("Adding provider_txn_id column ...")
        # ✅ Quote the table name because 'transaction' is reserved
        cur.execute('ALTER TABLE "transaction" ADD COLUMN provider_txn_id TEXT;')
        conn.commit()
        print("Added provider_txn_id column successfully.")

cur.close()
conn.close()
