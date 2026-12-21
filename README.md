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
| Severity trend line chart | `static/chart.js` |
| Automated tests (33) | `tests/` |

### API

`POST /api/symptoms`
```json
{ "patient_id": "demo-001", "description": "Headache", "severity": 6, "timestamp": "2026-12-20T09:00:00Z" }
```
`timestamp` is optional (defaults to now, UTC). Returns `201` with the saved entry, or `422` with field-level errors.

`GET /api/patients/{patient_id}/symptoms?order=asc|desc` returns that patient's entries sorted by timestamp (oldest first by default).

## Key decisions and trade-offs

- **FastAPI + pydantic**: validation is declared once in `schemas.py` and enforced before any DB code runs. Bad input never reaches SQL.
- **Defence in depth**: the same rules (non-empty description, severity 1–10) also exist as SQLite `CHECK` constraints, so a future code path that skips the API still cannot store bad data.
- **`StrictInt` for severity**: `"7"`, `7.5` and `true` are rejected rather than silently coerced.
- **Three layers**: routes (`main.py`) → validation (`schemas.py`) → SQL (`repository.py`). Only the repository knows SQL, so changing databases touches one file.
- **Timestamps** are stored as fixed-width UTC ISO strings, so ordering by text equals ordering by time. Ties are broken by `id`. Entries can be back-dated (patients often log later), but not set in the future.
- **SQLite**: zero setup, fine for a demo. For production I would move to Postgres and add migrations.
- **Chart is hand-written SVG** (about 50 lines, no library): works offline, no third-party scripts, easy to reason about. A library such as Chart.js would be better for zoom/tooltips on large data sets.
- **XSS safety**: the front-end writes user text with `textContent` (never `innerHTML`); the chart escapes text. This is tested manually with an `<img onerror>` payload.
- **Out of scope, as the brief allows**: authentication, deployment, external health-system integration. Without auth, anyone who knows a patient ID can read that patient's logs. That is acceptable for this exercise and the first thing to fix for real use.

## AI usage

**Tools used:** Claude (Anthropic) as a coding assistant, in a web chat with a sandboxed Linux environment. No other AI tools.

**What AI touched:** the first drafts of the code (backend, front-end, tests), this README, and the git commit history structure. Commits made with AI help carry a `Co-Authored-By: Claude` trailer.

**What was checked / changed afterwards** (edit this list to match what you personally did before submitting):
- Ran the full pytest suite (33 tests passing).
- Drove the real UI in a headless Chrome: added entries, back-dated entries, empty-description error, simulated network failure (form values preserved), and an XSS payload (rendered as text, not HTML).
- Read through every file and can explain the validation, sorting and error-handling paths in the demo video.
- Changes I made myself after review: _(fill in, e.g. renamed X, tightened Y)_

AI-written code can contain mistakes, so nothing here was accepted purely on trust: behaviour is pinned down by the tests above.

## Project layout

```
app/        main.py (routes) · schemas.py (validation) · repository.py (SQL) · database.py (schema)
static/     index.html · style.css · app.js (UI logic) · chart.js (SVG chart)
tests/      pytest suites for create, validation, sorting, isolation
```
