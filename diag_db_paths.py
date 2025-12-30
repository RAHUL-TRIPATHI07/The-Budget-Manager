# diag_db_paths.py
import os, sqlite3
from pathlib import Path

print("PWD:", os.getcwd())
proj_dir = Path(__file__).parent.resolve()
print("Project dir:", proj_dir)

# path resolved by sqlite simple check (file next to this script)
sqlite_db_path = proj_dir / "budget.db"
print("sqlite_db_path exists:", sqlite_db_path.exists(), "size:", sqlite_db_path.stat().st_size if sqlite_db_path.exists() else "N/A")
try:
    conn = sqlite3.connect(str(sqlite_db_path))
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    print("sqlite3 tables at", sqlite_db_path, ":", cur.fetchall())
    cur.close()
    conn.close()
except Exception as e:
    print("sqlite3 error:", type(e).__name__, e)

# Now ask SQLAlchemy which DB URL it is using and what it sees
try:
    from app import app, db
    with app.app_context():
        print("SQLALCHEMY DATABASE URI:", app.config.get('SQLALCHEMY_DATABASE_URI'))
        # engine.url may be a URL object; print string
        print("db.engine.url:", str(db.engine.url))
        inspector = db.inspect(db.engine)
        print("SQLAlchemy tables:", inspector.get_table_names())
        if 'transaction' in inspector.get_table_names():
            print("SQLAlchemy transaction columns:")
            for c in inspector.get_columns('transaction'):
                print(" -", c['name'], c['type'])
except Exception as e:
    print("SQLAlchemy import error:", type(e).__name__, e)
    import traceback
    traceback.print_exc()
