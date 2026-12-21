import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    """Fresh, isolated SQLite database for every test."""
    return TestClient(create_app(str(tmp_path / "test.db")))


def log(client, **overrides):
    payload = {"patient_id": "p1", "description": "headache", "severity": 5}
    payload.update(overrides)
    return client.post("/api/symptoms", json=payload)
