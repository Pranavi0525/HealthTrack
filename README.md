# HealthTrack – Patient Symptom Tracker

A small web app where a patient logs symptoms (description + severity 1–10 + time),
sees them in a table, and sees a severity trend line chart that a healthcare provider can read at a glance.

Built for the LaunchBae / AidenAI AI/ML Intern build round.

## Run it

Requires Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000 . Interactive API docs: http://localhost:8000/docs

Run the tests: `python -m pytest -q` (each test uses its own temporary SQLite file).

No VS Code needed: works in GitHub Codespaces, Replit or Google Colab-style terminals with the same commands.

## What is implemented

| Requirement | Where |
|---|---|
| Data model (patient ID, description, severity 1–10, timestamp) | `app/database.py` (table + CHECK constraints) |
| `POST /api/symptoms` with validation | `app/main.py`, rules in `app/schemas.py` |
| `GET /api/patients/{id}/symptoms`, sorted by timestamp | `app/main.py`, `app/repository.py` |
| Front-end form + table | `static/index.html`, `static/app.js` |
| Front-end error handling (network, validation, server errors) | `api()` and `submitEntry()` in `static/app.js` |
| Severity trend line chart | `static/chart.js` (Chart.js) |
| Automated tests | `tests/` |

### API

`POST /api/symptoms`
```json
{ "patient_id": "demo-001", "description": "Headache", "severity": 6, "timestamp": "2026-12-20T09:00:00Z" }
```
`timestamp` is optional (defaults to now, UTC). Returns `201` with the saved entry, or `422` with field-level errors.

`GET /api/patients/{patient_id}/symptoms?order=asc|desc` returns that patient's entries sorted by timestamp (oldest first by default).

### Added after the first version
- `PATCH` / `DELETE /api/patients/{id}/symptoms/{entry_id}`: scoped to that patient, otherwise 404.
- `GET /api/patients/{id}/summary`: count, average, highest, latest and trend per symptom (`app/insights.py`).
- `GET /api/patients/{id}/export.csv`: formula-injection safe.
- Security headers, including a Content-Security-Policy and `no-store` on API responses.

### Filters, limits and storage
- The list endpoint takes `start`, `end`, `limit` (1-1000) and `offset`; `X-Total-Count` gives the total.
- Writes are limited to 120 per minute per client (in memory, so per process).
- SQLAlchemy Core with Alembic migrations (`migrations/`), applied at startup.
- The chart uses a vendored Chart.js. The UI filters by date and shows 10 rows per page.
- Browser tests: run `python -m playwright install --with-deps chromium` once, then `python -m pytest -q`.

## Key decisions and trade-offs

- **FastAPI + pydantic**: validation is declared once in `schemas.py` and enforced before any DB code runs. Bad input never reaches SQL.
- **Defence in depth**: the same rules (non-empty description, severity 1–10) also exist as SQLite `CHECK` constraints, so a future code path that skips the API still cannot store bad data.
- **`StrictInt` for severity**: `"7"`, `7.5` and `true` are rejected rather than silently coerced.
- **Three layers**: routes (`main.py`) → validation (`schemas.py`) → SQL (`repository.py`). Only the repository knows SQL, so changing databases touches one file.
- **Timestamps** are stored as fixed-width UTC ISO strings, so ordering by text equals ordering by time. Ties are broken by `id`. Entries can be back-dated (patients often log later), but not set in the future.
- **SQLite**: zero setup, fine for a demo. For production I would move to Postgres.
- **XSS safety**: the front-end writes user text with `textContent` (never `innerHTML`); This is tested manually with an `<img onerror>` payload.
- **Out of scope, as the brief allows**: authentication, deployment, external health-system integration. Without auth, anyone who knows a patient ID can read that patient's logs. That is acceptable for this exercise and the first thing to fix for real use.

## AI usage

**Tools used:** Claude (Anthropic), in a web chat with a sandboxed Linux environment.

**What AI touched:** the code (backend, front-end, tests, scripts), this README and the commit structure.

**What was verified:** Claude ran the pytest suite, the edge-case script and a headless-browser check. I ran the first version's tests and edge-case script in GitHub Codespaces and tried the UI there.

**What I changed or verified on the latest version:** _(to be filled in by me)_

## Project layout

```
app/        main.py (routes) · schemas.py (validation) · repository.py (SQL) · database.py (schema)
static/     index.html · style.css · app.js (UI logic) · chart.js (trend chart)
tests/      pytest suites for create, validation, sorting, isolation
```
