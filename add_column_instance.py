# add_column_instance.py
import sqlite3, os
from pathlib import Path

# load app to get SQLALCHEMY engine URL
from app import app, db

with app.app_context():
    engine_url = db.engine.url
    # SQLAlchemy URL.database gives the file path for sqlite
    db_path = engine_url.database
    print("SQLAlchemy engine url:", str(engine_url))
    print("Resolved DB path used by SQLAlchemy:", db_path)

# ensure path exists
db_path = Path(db_path)
print("Exists:", db_path.exists(), "Size:", db_path.stat().st_size if db_path.exists() else "N/A")

conn = sqlite3.connect(str(db_path))
cur = conn.cursor()

# check whether transaction table exists in this DB
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transaction';")
if not cur.fetchone():
    print("Table 'transaction' does not exist in this DB. Nothing to alter.")
else:
    cur.execute("PRAGMA table_info('transaction')")
    cols = [r[1] for r in cur.fetchall()]
    print("Existing columns in 'transaction':", cols)
    if "provider_txn_id" in cols:
        print("provider_txn_id already exists. Nothing to do.")
    else:
        print("Adding provider_txn_id column ...")
        # quote table name since it's a reserved word
        cur.execute('ALTER TABLE "transaction" ADD COLUMN provider_txn_id TEXT;')
        conn.commit()
        print("Added provider_txn_id column successfully.")
        cur.execute("PRAGMA table_info('transaction')")
        print("Columns now:", [r[1] for r in cur.fetchall()])

cur.close()
conn.close()

