# HealthTrack: Patient Symptom Tracker

This is my build for the AidenAI AI/ML Intern round on LaunchBae. A patient logs symptoms with a severity from 1 to 10, sees the history in a table and a trend chart, and can share a summary or CSV file with a healthcare provider.

I don't have a coding setup on my laptop, so I ran everything in GitHub Codespaces. I used Claude to write the code, and the "AI usage" section below says what it did and what I checked.

## Run it

You need Python 3.10 or newer. In Codespaces or any terminal:

```bash
pip install -r requirements-dev.txt
uvicorn app.main:app
```

Open http://localhost:8000 (in Codespaces, open the forwarded port). API docs are at `/docs`.

Optional demo data, with the server running: `python scripts/seed_demo.py demo-001`, then load `demo-001` in the app.

## Test it

```bash
python -m playwright install --with-deps chromium   # once, for the browser tests
python -m pytest -q                                 # 60 tests
python scripts/check_edge_cases.py                  # 51 checks against the running server
```

GitHub Actions runs the pytest suite on every push.

## What the brief asked for

| Requirement | How I met it |
|---|---|
| Must: data model | `symptom_logs` table with patient ID, description, severity, timestamp (`app/database.py`) |
| Must: submit endpoint with validation | `POST /api/symptoms`, rules in `app/schemas.py` |
| Must: sorted history for a patient | `GET /api/patients/{id}/symptoms` |
| Should: form and table | `static/index.html`, `static/app.js` |
| Should: error handling | Messages for network, validation and rate-limit errors; typed text is kept |
| Could: trend chart | `static/chart.js` using Chart.js |

## Extra features

- Edit and delete an entry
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

- There is no login, so anyone who knows a patient ID can read, edit or delete that patient's entries. The brief did not require authentication, but I would add it first in a real product.
- The trend compares earlier and later averages, so it can miss a peak in the middle. It is not medical advice.
- The rate limit is kept in memory, so it resets on restart.
- The summary and CSV ignore the date filter.
- Spelling variants such as "headache" and "head ache" count as different symptoms.

## AI usage

**Tool:** Claude (Anthropic), in a web chat.

**What it did:** wrote the backend, front-end, tests, scripts, commit messages and this README.

**What I did:** applied the changes in Codespaces, ran the edge-case script (51/51 passed on an earlier version), tried the app in the browser, and checked that the GitHub Actions run passes.

## Project layout

```
app/          routes, validation, queries, insights, rate limit
migrations/   database migrations
static/       web page, scripts and Chart.js
tests/        API, database and browser tests
scripts/      demo data and edge-case checks
```
