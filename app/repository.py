"""Data access. The only module that contains SQL (always parameterised)."""
import sqlite3
from datetime import datetime, timezone
from typing import Optional


def format_ts(value: datetime) -> str:
    """Fixed-width UTC string so that text ordering == time ordering."""
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + \
        f"{value.microsecond // 1000:03d}Z"


def add_symptom(conn: sqlite3.Connection, patient_id: str, description: str,
                severity: int, timestamp: Optional[datetime] = None) -> dict:
    ts = format_ts(timestamp or datetime.now(timezone.utc))
    cur = conn.execute(
        "INSERT INTO symptom_logs (patient_id, description, severity, timestamp) "
        "VALUES (?, ?, ?, ?)",
        (patient_id, description, severity, ts),
    )
    conn.commit()
    return {"id": cur.lastrowid, "patient_id": patient_id,
            "description": description, "severity": severity, "timestamp": ts}


def list_symptoms(conn: sqlite3.Connection, patient_id: str,
                  newest_first: bool = False) -> list[dict]:
    direction = "DESC" if newest_first else "ASC"  # whitelisted, never user text
    rows = conn.execute(
        "SELECT id, patient_id, description, severity, timestamp "
        "FROM symptom_logs WHERE patient_id = ? "
        f"ORDER BY timestamp {direction}, id {direction}",
        (patient_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def update_symptom(conn: sqlite3.Connection, patient_id: str, entry_id: int,
                   description: Optional[str], severity: Optional[int]) -> Optional[dict]:
    """Returns None if this patient has no such entry."""
    cur = conn.execute(
        "UPDATE symptom_logs SET description = COALESCE(?, description), "
        "severity = COALESCE(?, severity) WHERE id = ? AND patient_id = ?",
        (description, severity, entry_id, patient_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        return None
    return dict(conn.execute("SELECT * FROM symptom_logs WHERE id = ?", (entry_id,)).fetchone())


def delete_symptom(conn: sqlite3.Connection, patient_id: str, entry_id: int) -> bool:
    cur = conn.execute(
        "DELETE FROM symptom_logs WHERE id = ? AND patient_id = ?", (entry_id, patient_id)
    )
    conn.commit()
    return cur.rowcount > 0
