"""SQLite connection handling and schema.

SQLite keeps setup to zero (no server to install) which suits a 3-hour
exercise; the repository layer is the only code that talks SQL, so swapping
the database later means touching one file.
"""
import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = os.environ.get(
    "HEALTHTRACK_DB", str(Path(__file__).resolve().parent.parent / "healthtrack.db")
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS symptom_logs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id   TEXT    NOT NULL,
    description  TEXT    NOT NULL CHECK (length(trim(description)) > 0),
    severity     INTEGER NOT NULL CHECK (severity BETWEEN 1 AND 10),
    timestamp    TEXT    NOT NULL  -- ISO-8601 UTC, fixed width, sorts lexically
);
CREATE INDEX IF NOT EXISTS idx_logs_patient_time
    ON symptom_logs (patient_id, timestamp);
"""


def init_db(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA)


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
