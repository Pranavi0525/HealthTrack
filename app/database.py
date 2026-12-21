"""Table definition, engine and migrations (SQLAlchemy Core + Alembic)."""
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import (CheckConstraint, Column, Index, Integer, MetaData, Table, Text, Float,
                        create_engine)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = os.environ.get("HEALTHTRACK_DB", str(ROOT / "healthtrack.db"))

metadata = MetaData()
symptom_logs = Table(
    "symptom_logs", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("patient_id", Text, nullable=False),
    Column("description", Text, nullable=False),
    Column("severity", Integer, nullable=False),
    Column("timestamp", Text, nullable=False),  # fixed-width ISO-8601 UTC, sorts as text
    CheckConstraint("length(trim(description)) > 0"),
    CheckConstraint("severity BETWEEN 1 AND 10"),
    Index("idx_logs_patient_time", "patient_id", "timestamp"),
    sqlite_autoincrement=True,
)

rate_hits = Table(
    "rate_hits", metadata,
    Column("client", Text, nullable=False),
    Column("at", Float, nullable=False),
)


def init_db(db_path: str):
    """Apply pending migrations, then return a pooled engine."""
    url = f"sqlite:///{db_path}"
    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(config, "head")
    return create_engine(url, connect_args={"check_same_thread": False})
