# check_db.py
import os, sqlite3, sys
from pathlib import Path

print("PWD:", os.getcwd())
db_path = Path(os.path.join(os.getcwd(), "budget.db"))
print("Expected DB path:", db_path)
print("Exists:", db_path.exists())
if db_path.exists():
    print("Size (bytes):", db_path.stat().st_size)
else:
    print("budget.db not found at expected path.")

# Check SQLite tables directly
try:
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cur.fetchall()
    print("SQLite tables:", tables)
    cur.close()
    conn.close()
except Exception as e:
    print("SQLite error:", type(e).__name__, e)

# Now check what SQLAlchemy sees via your Flask app
try:
    # import app inside try so error trace prints here
    from app import app, db
    with app.app_context():
        inspector = db.inspect(db.engine)
        print("SQLAlchemy tables:", inspector.get_table_names())
        if 'transaction' in inspector.get_table_names():
            print("Transaction columns (SQLAlchemy):")
            for c in inspector.get_columns('transaction'):
                print(" -", c['name'], c['type'])
        else:
            print("SQLAlchemy reports no 'transaction' table")
except Exception as e:
    print("SQLAlchemy/Flask error:", type(e).__name__)
    import traceback
    traceback.print_exc()
