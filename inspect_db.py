# inspect_db.py
from app import app, db
with app.app_context():
    inspector = db.inspect(db.engine)
    print("Tables:", inspector.get_table_names())
    if 'transaction' in inspector.get_table_names():
        print("\ntransaction columns:")
        for c in inspector.get_columns('transaction'):
            print(" -", c['name'], c['type'])
    else:
        print("\nNo 'transaction' table found.")
