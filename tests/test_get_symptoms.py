from .conftest import log


def test_empty_for_unknown_patient(client):
    res = client.get("/api/patients/nobody/symptoms")
    assert res.status_code == 200
    assert res.json() == []


def test_sorted_by_timestamp_not_insertion_order(client):
    # Inserted out of order on purpose: back-dated entries arrive later.
    log(client, description="third", timestamp="2024-03-03T00:00:00Z")
    log(client, description="first", timestamp="2024-01-01T00:00:00Z")
    log(client, description="second", timestamp="2024-02-02T00:00:00Z")
    res = client.get("/api/patients/p1/symptoms")
    assert [r["description"] for r in res.json()] == ["first", "second", "third"]


def test_descending_order_option(client):
    log(client, description="old", timestamp="2024-01-01T00:00:00Z")
    log(client, description="new", timestamp="2024-02-01T00:00:00Z")
    res = client.get("/api/patients/p1/symptoms?order=desc")
    assert [r["description"] for r in res.json()] == ["new", "old"]


def test_invalid_order_rejected(client):
    assert client.get("/api/patients/p1/symptoms?order=sideways").status_code == 422


def test_only_returns_requested_patients_logs(client):
    log(client, patient_id="alice", description="a")
    log(client, patient_id="bob", description="b")
    res = client.get("/api/patients/alice/symptoms").json()
    assert [r["description"] for r in res] == ["a"]


def test_identical_timestamps_keep_stable_order(client):
    for name in ["a", "b", "c"]:
        log(client, description=name, timestamp="2024-01-01T00:00:00Z")
    res = client.get("/api/patients/p1/symptoms").json()
    assert [r["description"] for r in res] == ["a", "b", "c"]


def test_invalid_patient_id_in_url_rejected(client):
    assert client.get("/api/patients/bad%20id/symptoms").status_code == 422


def test_sql_injection_string_is_just_data(client):
    # Not valid as patient_id (rejected), but valid as free-text description:
    payload = "'); DROP TABLE symptom_logs;--"
    assert log(client, description=payload).status_code == 201
    res = client.get("/api/patients/p1/symptoms").json()
    assert res[0]["description"] == payload  # stored verbatim, table still exists
