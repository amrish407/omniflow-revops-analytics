"""
Warehouse Schema Initializer
Creates the Kimball Star Schema tables and indexes in SQLite.
"""
import sqlite3
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.config import DATABASE_PATH, SQL_DIR

def init_warehouse_db():
    print(f"[*] Initializing Warehouse Database at {DATABASE_PATH}...")
    schema_sql_path = SQL_DIR / "01_schema_definition.sql"
    with open(schema_sql_path, "r", encoding="utf-8") as f:
        ddl = f.read()

    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.executescript(ddl)
    conn.commit()
    conn.close()
    print("[✓] Star schema tables & performance indexes successfully initialized.")

if __name__ == "__main__":
    init_warehouse_db()
