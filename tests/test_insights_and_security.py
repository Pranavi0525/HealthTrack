import pytest

from app.insights import summarize, to_csv_safe, trend
from tests.conftest import log


@pytest.mark.parametrize("values,expected", [
    ([5, 5, 5], "not enough data"), ([2, 2, 6, 6], "worsening"),
    ([8, 8, 3, 3], "improving"), ([5, 5, 5, 6], "stable"),
])
def test_trend(values, expected):
    assert trend(values) == expected


def test_summary_groups_spelling_variants():
    rows = summarize([{"description": "Head  Ache", "severity": 4},
                      {"description": "head ache", "severity": 7}])
    assert rows == [{"symptom": "head ache", "count": 2, "average": 5.5,
                     "highest": 7, "latest": 7, "trend": "not enough data"}]


def test_summary_and_csv_are_per_patient(client):
    log(client, description="=1+1")
    log(client, patient_id="p2", description="private")
    assert [r["symptom"] for r in client.get("/api/patients/p1/summary").json()] == ["=1+1"]
    text = client.get("/api/patients/p1/export.csv").text
    assert "'=1+1" in text and "private" not in text


@pytest.mark.parametrize("value", ["=x", "+x", "-x", "@x"])
def test_csv_formula_is_neutralised(value):
    assert to_csv_safe(value) == "'" + value


def test_security_headers(client):
    res = client.get("/api/patients/p1/symptoms")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["Cache-Control"] == "no-store"
    assert "default-src 'self'" in res.headers["Content-Security-Policy"]
    assert "Content-Security-Policy" not in client.get("/docs").headers


def test_spacing_and_hyphen_variants_are_one_symptom():
    rows = summarize([{"description": d, "severity": 4}
                      for d in ("Headache", "head ache", "Head-ache")])
    assert [(r["symptom"], r["count"]) for r in rows] == [("headache", 3)]


def test_peak_in_the_middle_is_reported():
    assert trend([3, 4, 9, 9, 4, 3]) == "stable, with a spike"
