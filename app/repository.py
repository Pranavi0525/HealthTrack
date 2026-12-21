"""Data access. The only module that queries the database (always parameterised)."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.engine import Connection

from .database import symptom_logs as logs


def format_ts(value: datetime) -> str:
    """Fixed-width UTC string so that text ordering == time ordering."""
    value = value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond // 1000:03d}Z"


def add_symptom(conn: Connection, patient_id: str, description: str, severity: int,
                timestamp: Optional[datetime] = None) -> dict:
    row = {"patient_id": patient_id, "description": description, "severity": severity,
           "timestamp": format_ts(timestamp or datetime.now(timezone.utc))}
    new_id = conn.execute(insert(logs).values(**row)).inserted_primary_key[0]
    conn.commit()
    return {"id": new_id, **row}


def _filters(patient_id, start, end):
    where = [logs.c.patient_id == patient_id]
    if start:
        where.append(logs.c.timestamp >= format_ts(start))
    if end:
        where.append(logs.c.timestamp <= format_ts(end))
    return where


def list_symptoms(conn: Connection, patient_id: str, newest_first: bool = False,
                  start: Optional[datetime] = None, end: Optional[datetime] = None,
                  limit: Optional[int] = None, offset: int = 0) -> list[dict]:
    order = [c.desc() if newest_first else c.asc() for c in (logs.c.timestamp, logs.c.id)]
    query = select(logs).where(*_filters(patient_id, start, end)).order_by(*order)
    if limit is not None:
        query = query.limit(limit)
    return [dict(r) for r in conn.execute(query.offset(offset)).mappings()]


def count_symptoms(conn: Connection, patient_id: str, start=None, end=None) -> int:
    query = select(func.count()).select_from(logs).where(*_filters(patient_id, start, end))
    return conn.execute(query).scalar_one()


def update_symptom(conn: Connection, patient_id: str, entry_id: int,
                   description: Optional[str], severity: Optional[int]) -> Optional[dict]:
    """Returns None if this patient has no such entry."""
    changes = {k: v for k, v in (("description", description), ("severity", severity))
               if v is not None}
    mine = (logs.c.id == entry_id) & (logs.c.patient_id == patient_id)
    if conn.execute(update(logs).where(mine).values(**changes)).rowcount == 0:
        return None
    conn.commit()
    return dict(conn.execute(select(logs).where(mine)).mappings().one())


def delete_symptom(conn: Connection, patient_id: str, entry_id: int) -> bool:
    mine = (logs.c.id == entry_id) & (logs.c.patient_id == patient_id)
    deleted = conn.execute(delete(logs).where(mine)).rowcount > 0
    conn.commit()
    return deleted
