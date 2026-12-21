import pytest

from .conftest import log


def test_creates_entry_and_returns_it(client):
    res = log(client, description="  Migraine  ", severity=7)
    assert res.status_code == 201
    body = res.json()
    assert body["id"] == 1
    assert body["patient_id"] == "p1"
    assert body["description"] == "Migraine"  # whitespace trimmed
    assert body["severity"] == 7
    assert body["timestamp"].endswith("Z")  # server filled in a UTC timestamp


@pytest.mark.parametrize("description", ["", "   ", "\n\t"])
def test_rejects_empty_description(client, description):
    assert log(client, description=description).status_code == 422


def test_rejects_missing_description(client):
    res = client.post("/api/symptoms", json={"patient_id": "p1", "severity": 5})
    assert res.status_code == 422


@pytest.mark.parametrize("severity", [0, -1, 11, 100])
def test_rejects_out_of_range_severity(client, severity):
    assert log(client, severity=severity).status_code == 422


@pytest.mark.parametrize("severity", [1, 10])
def test_accepts_severity_boundaries(client, severity):
    assert log(client, severity=severity).status_code == 201


@pytest.mark.parametrize("severity", ["5", 5.5, True, None])
def test_rejects_non_integer_severity(client, severity):
    assert log(client, severity=severity).status_code == 422


@pytest.mark.parametrize("patient_id", ["", "  ", "a b", "../etc", "x'; DROP TABLE t;--"])
def test_rejects_bad_patient_id(client, patient_id):
    assert log(client, patient_id=patient_id).status_code == 422


def test_rejects_overlong_description(client):
    assert log(client, description="x" * 501).status_code == 422


def test_rejected_requests_store_nothing(client):
    log(client, severity=99)
    log(client, description="")
    assert client.get("/api/patients/p1/symptoms").json() == []


def test_rejects_future_timestamp(client):
    assert log(client, timestamp="2999-01-01T00:00:00Z").status_code == 422


def test_naive_timestamp_treated_as_utc(client):
    res = log(client, timestamp="2024-05-01T10:00:00")
    assert res.status_code == 201
    assert res.json()["timestamp"] == "2024-05-01T10:00:00.000Z"


def test_timezone_offset_converted_to_utc(client):
    res = log(client, timestamp="2024-05-01T10:00:00+05:30")
    assert res.json()["timestamp"] == "2024-05-01T04:30:00.000Z"
