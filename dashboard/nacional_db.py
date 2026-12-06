import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).resolve().parent.parent / "db" / "nacional2026.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
