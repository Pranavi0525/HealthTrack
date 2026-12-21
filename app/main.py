"""HTTP layer: routes only. Validation is in schemas.py, SQL in repository.py."""
import sqlite3
from pathlib import Path
from typing import Annotated, Iterator, Literal

from fastapi import Depends, FastAPI, HTTPException, Path as PathParam, Query
from fastapi.staticfiles import StaticFiles

from . import repository
from .database import DEFAULT_DB_PATH, connect, init_db
from .schemas import PatientId, SymptomCreate, SymptomOut, SymptomUpdate

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app(db_path: str = DEFAULT_DB_PATH) -> FastAPI:
    """App factory so tests can run against an isolated temporary database."""
    init_db(db_path)
    app = FastAPI(title="HealthTrack", version="1.0.0")

    def get_conn() -> Iterator[sqlite3.Connection]:
        conn = connect(db_path)
        try:
            yield conn
        finally:
            conn.close()

    Conn = Annotated[sqlite3.Connection, Depends(get_conn)]

    @app.post("/api/symptoms", response_model=SymptomOut, status_code=201)
    def create_symptom(payload: SymptomCreate, conn: Conn):
        """Log a symptom. Invalid input is rejected with 422 before any DB write."""
        return repository.add_symptom(
            conn, payload.patient_id, payload.description,
            payload.severity, payload.timestamp,
        )

    @app.get("/api/patients/{patient_id}/symptoms", response_model=list[SymptomOut])
    def get_patient_symptoms(
        patient_id: Annotated[str, PathParam(min_length=1, max_length=64,
                                             pattern=r"^[A-Za-z0-9_-]+$")],
        conn: Conn,
        order: Annotated[Literal["asc", "desc"], Query()] = "asc",
    ):
        """All logs for one patient, sorted by timestamp (oldest first by default)."""
        return repository.list_symptoms(conn, patient_id, newest_first=(order == "desc"))

    Pid = Annotated[str, PathParam(max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]
    EntryId = Annotated[int, PathParam(ge=1, le=2**63 - 1)]
    entry_url = "/api/patients/{patient_id}/symptoms/{entry_id}"

    @app.patch(entry_url, response_model=SymptomOut)
    def edit_symptom(patient_id: Pid, entry_id: EntryId, payload: SymptomUpdate, conn: Conn):
        row = repository.update_symptom(
            conn, patient_id, entry_id, payload.description, payload.severity)
        if row is None:
            raise HTTPException(404, "entry not found")
        return row

    @app.delete(entry_url, status_code=204)
    def remove_symptom(patient_id: Pid, entry_id: EntryId, conn: Conn):
        if not repository.delete_symptom(conn, patient_id, entry_id):
            raise HTTPException(404, "entry not found")

    # Mounted last so it never shadows the /api routes.
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app


app = create_app()
