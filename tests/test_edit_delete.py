import pytest


@pytest.fixture()
def entry(client):
    body = {"patient_id": "p1", "description": "headache", "severity": 5}
    return client.post("/api/symptoms", json=body).json()


def url(entry, patient="p1"):
    return f"/api/patients/{patient}/symptoms/{entry['id']}"


def test_edit_changes_only_sent_fields(client, entry):
    res = client.patch(url(entry), json={"severity": 8})
    assert res.status_code == 200
    assert (res.json()["severity"], res.json()["description"]) == (8, "headache")
    assert res.json()["timestamp"] == entry["timestamp"]


@pytest.mark.parametrize("body", [
    {}, {"severity": 11}, {"severity": "5"}, {"description": "  "}, {"patient_id": "p2"},
])
def test_edit_rejects_bad_input(client, entry, body):
    assert client.patch(url(entry), json=body).status_code == 422


def test_other_patient_cannot_edit_or_delete(client, entry):
    assert client.patch(url(entry, "p2"), json={"severity": 1}).status_code == 404
    assert client.delete(url(entry, "p2")).status_code == 404
    assert client.get("/api/patients/p1/symptoms").json() == [entry]


def test_delete(client, entry):
    assert client.delete(url(entry)).status_code == 204
    assert client.delete(url(entry)).status_code == 404
    assert client.get("/api/patients/p1/symptoms").json() == []
