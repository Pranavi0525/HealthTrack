"""Load two weeks of realistic demo data through the public API.

Usage: python scripts/seed_demo.py [patient_id] [base_url]
"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

PATIENT = sys.argv[1] if len(sys.argv) > 1 else "demo-001"
BASE = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"

# (days ago, hour, symptom, severity): headaches build up then ease after day 5
DATA = [
    (13, 9, "Headache", 3), (12, 20, "Fatigue", 4), (11, 8, "Headache", 4),
    (10, 14, "Nausea", 2), (9, 9, "Headache", 5), (8, 21, "Fatigue", 5),
    (7, 10, "Headache", 7), (6, 7, "Nausea", 5), (6, 19, "Headache", 8),
    (5, 9, "Headache", 9), (4, 13, "Fatigue", 6), (3, 8, "Headache", 6),
    (2, 18, "Nausea", 3), (1, 9, "Headache", 4), (0, 7, "Headache", 2),
]


def post(body):
    req = urllib.request.Request(f"{BASE}/api/symptoms", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as res:
        return res.status


now = datetime.now(timezone.utc)
ok = 0
for days_ago, hour, name, sev in DATA:
    ts = (now - timedelta(days=days_ago)).replace(hour=hour, minute=0, second=0, microsecond=0)
    if ts > now:  # "today" entries must not be in the future
        ts = now - timedelta(minutes=1)
    ok += post({"patient_id": PATIENT, "description": name, "severity": sev,
                "timestamp": ts.isoformat()}) == 201
print(f"Loaded {ok}/{len(DATA)} entries for patient '{PATIENT}'. Open the app and load that ID.")
