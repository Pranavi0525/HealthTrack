"""HTTP layer: routes only. Validation is in schemas.py, SQL in repository.py."""
import csv
import io
import sqlite3
from pathlib import Path
from typing import Annotated, Iterator, Literal

from fastapi import Depends, FastAPI, HTTPException, Path as PathParam, Query, Request, Response
from fastapi.staticfiles import StaticFiles

from . import insights, repository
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

    @app.get("/api/patients/{patient_id}/summary")
    def patient_summary(patient_id: Pid, conn: Conn):
        """Per-symptom statistics and trend for a healthcare provider."""
        return insights.summarize(repository.list_symptoms(conn, patient_id))

    @app.get("/api/patients/{patient_id}/export.csv")
    def export_csv(patient_id: Pid, conn: Conn):
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["timestamp", "description", "severity"])
        for e in repository.list_symptoms(conn, patient_id):
            writer.writerow(
                [e["timestamp"], insights.to_csv_safe(e["description"]), e["severity"]])
        name = f'attachment; filename="{patient_id}-symptoms.csv"'
        return Response(out.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": name})

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"  # health data
        if request.url.path not in ("/docs", "/redoc", "/openapi.json"):  # docs use a CDN
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'")
        return response

    # Mounted last so it never shadows the /api routes.
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app


app = create_app()
