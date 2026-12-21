# HealthTrack: Patient Symptom Tracker

A web application that lets patients log and track symptoms over time and share a clear history with their healthcare provider.

Each entry records a description, a severity from 1 to 10 and a timestamp. Patients see their history in a table and trend chart, and providers get a per-symptom summary and CSV export.

**Stack:** Python, FastAPI, pydantic, SQLAlchemy, Alembic, SQLite, HTML/JavaScript, Chart.js, pytest, Playwright, GitHub Actions.

Built for the AidenAI AI/ML Intern build round on LaunchBae.

## Getting started

Requires Python 3.10 or newer.

```bash
pip install -r requirements-dev.txt
uvicorn app.main:app
```

Open http://localhost:8000. Interactive API documentation is at `/docs`.

Optional demo data, with the server running: `python scripts/seed_demo.py demo-001`, then load `demo-001` in the app.

## Testing

```bash
python -m playwright install --with-deps chromium   # once, for the browser tests
python -m pytest -q                                 # 65 tests
python scripts/check_edge_cases.py                  # 51 checks against the running server
```

GitHub Actions runs the pytest suite on every push.

## Requirements coverage

| Requirement | Implementation |
|---|---|
| Must: data model | `symptom_logs` table with patient ID, description, severity, timestamp (`app/database.py`) |
| Must: submit endpoint with validation | `POST /api/symptoms`, rules in `app/schemas.py` |
| Must: sorted history for a patient | `GET /api/patients/{id}/symptoms` |
| Should: form and table | `static/index.html`, `static/app.js` |
| Should: error handling | Messages for network, validation and rate-limit errors; typed text is kept |
| Could: trend chart | `static/chart.js` using Chart.js |

## Additional features

- Edit and delete an entry
- Symptom suggestions, with a warning (not a block) for unrecognised text
- Per-symptom summary for the provider, with a trend
- CSV download
- Date filter and paging
- Write rate limit and security headers

## API

| Method and path | Purpose |
|---|---|
| `POST /api/symptoms` | Add an entry |
| `GET /api/patients/{id}/symptoms` | List entries (`order`, `start`, `end`, `limit`, `offset`) |
| `PATCH /api/patients/{id}/symptoms/{entry_id}` | Change description or severity |
| `DELETE /api/patients/{id}/symptoms/{entry_id}` | Delete an entry |
| `GET /api/patients/{id}/summary` | Count, average, highest, latest and trend per symptom |
| `GET /api/patients/{id}/export.csv` | Download the history |

## Key decisions

- **FastAPI and pydantic.** Input is validated before it reaches the database. Severity is strict, so `"5"`, `5.5` and `true` are rejected.
- **Checks in two places.** The database also refuses empty descriptions and out-of-range severity.
- **Separate layers.** Routes, validation, queries and insights each have their own file.
- **SQLite with SQLAlchemy and Alembic.** No database server to install, and schema changes are tracked as migrations.
- **Times stored in UTC** in a fixed format, so sorting the text sorts by time.
- **Safe output.** The page shows user text as plain text, and the CSV export stops it running as a spreadsheet formula.
- **Chart.js stored in the repo**, so the page loads no third-party scripts.

## Limitations

- There is no login, so anyone who knows a patient ID can read, edit or delete that patient's entries. The brief did not require authentication, and it is the first addition needed for real use.
- The trend is a simple rule (early versus late average, plus a spike flag), not medical advice.
- The rate limit is stored in the local SQLite file, so separate servers would not share it.
- Symptom matching ignores case, spaces and hyphens. It does not guess typos, to avoid merging different conditions.

## AI usage

**Tool used:** Claude (Anthropic), through its web chat.

**Scope of AI assistance:** backend, front-end, tests, scripts, commit messages and this README.

**My verification:** applied the changes to the repository, ran the edge-case script (51/51 passed), tried the application in the browser and confirmed that the GitHub Actions run passes.

## Project layout

```
app/          routes, validation, queries, insights, rate limit
migrations/   database migrations
static/       web page, scripts and Chart.js
tests/        API, database and browser tests
scripts/      demo data and edge-case checks
```
