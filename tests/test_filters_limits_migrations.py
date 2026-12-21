import sqlite3

from fastapi.testclient import TestClient

from app.main import create_app
from app.ratelimit import RateLimiter
from tests.conftest import log

URL = "/api/patients/p1/symptoms"


def test_date_range_and_pagination(client):
    for d in range(1, 6):
        log(client, description=f"d{d}", timestamp=f"2024-01-0{d}T12:00:00Z")
    res = client.get(URL, params={"start": "2024-01-02T12:00:00Z",
                                  "end": "2024-01-04T12:00:00Z", "limit": 2, "offset": 1})
    assert [r["description"] for r in res.json()] == ["d3", "d4"]
    assert res.headers["X-Total-Count"] == "3"


def test_bad_range_and_limit_rejected(client):
    bad = {"start": "2024-02-01T00:00:00Z", "end": "2024-01-01T00:00:00Z"}
    assert client.get(URL, params=bad).status_code == 422
    assert client.get(URL, params={"limit": 0}).status_code == 422


def test_writes_are_rate_limited_but_reads_are_not(tmp_path):
    client = TestClient(create_app(str(tmp_path / "r.db"), rate_limit=2))
    assert [log(client).status_code for _ in range(3)] == [201, 201, 429]
    assert client.get(URL).status_code == 200


def test_rate_limit_window_expires():
    now = [0.0]
    limiter = RateLimiter(1, window=60, clock=lambda: now[0])
    assert limiter.retry_after("a") == 0
    assert limiter.retry_after("a") > 0
    now[0] = 61
    assert limiter.retry_after("a") == 0


def test_migration_keeps_data_from_first_version(tmp_path):
    path = str(tmp_path / "old.db")
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE symptom_logs (id INTEGER PRIMARY KEY, patient_id TEXT, "
                   "description TEXT, severity INTEGER, timestamp TEXT)")
        db.execute("INSERT INTO symptom_logs VALUES (1,'p1','old',4,'2024-01-01T00:00:00.000Z')")
    client = TestClient(create_app(path))
    assert client.get(URL).json()[0]["description"] == "old"
