import sqlite3
from pathlib import Path

DB_PATH = Path("data/app.sqlite")


if not DB_PATH.exists():
    raise SystemExit("Database file does not exist. Run: python scripts/init_db.py")

with sqlite3.connect(DB_PATH) as connection:
    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name",
    ).fetchall()
    print("Tables:")
    for (table_name,) in tables:
        count = connection.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
        print(f"- {table_name}: {count} rows")
