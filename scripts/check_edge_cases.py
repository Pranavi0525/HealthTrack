"""Black-box edge-case checks against a RUNNING server (complements the pytest suite).

Usage: python scripts/check_edge_cases.py [base_url]
Uses a unique throw-away patient ID so it never touches demo data.
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
PID = f"edge-{int(time.time())}"
results = []


def call(method, path, body=None, raw=None, headers=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    hdr = {"Content-Type": "application/json"} if headers is None else headers
    req = urllib.request.Request(BASE + path, data, hdr, method=method)
    try:
        with urllib.request.urlopen(req) as res:
            return res.status, json.loads(res.read() or "null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:
            return e.code, None


def post(**kw):
    body = {"patient_id": PID, "description": "Headache", "severity": 5}
    body.update(kw)
    return call("POST", "/api/symptoms", body)


def check(name, got, want):
    ok = got == want
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name:<52} got={got} want={want}")


print(f"Testing {BASE} with patient '{PID}'\n--- validation: description ---")
check("normal entry accepted", post()[0], 201)
check("empty description rejected", post(description="")[0], 422)
check("spaces-only description rejected", post(description="   ")[0], 422)
check("tabs/newlines-only description rejected", post(description="\n\t ")[0], 422)
check("description missing rejected", call("POST", "/api/symptoms", {"patient_id": PID, "severity": 5})[0], 422)
check("description null rejected", post(description=None)[0], 422)
check("description number rejected", post(description=123)[0], 422)
check("description exactly 500 chars accepted", post(description="a" * 500)[0], 201)
check("description 501 chars rejected", post(description="a" * 501)[0], 422)
check("unicode/emoji description accepted", post(description="सिर दर्द 🤕")[0], 201)

print("--- validation: severity ---")
for s in (1, 10):
    check(f"severity {s} (boundary) accepted", post(severity=s)[0], 201)
for s in (0, -1, 11, 999):
    check(f"severity {s} rejected", post(severity=s)[0], 422)
for s in ("5", 5.5, True, None, [5]):
    check(f"severity {s!r} (wrong type) rejected", post(severity=s)[0], 422)
check("severity missing rejected", call("POST", "/api/symptoms", {"patient_id": PID, "description": "x"})[0], 422)

print("--- validation: patient id ---")
for p in ("", "  ", "has space", "../etc/passwd", "a;b", "x" * 65):
    check(f"patient_id {p[:20]!r} rejected", post(patient_id=p)[0], 422)
check("patient_id 64 chars accepted", post(patient_id="x" * 64)[0], 201)
check("patient_id missing rejected", call("POST", "/api/symptoms", {"description": "x", "severity": 5})[0], 422)

print("--- validation: timestamp ---")
check("future timestamp rejected", post(timestamp="2999-01-01T00:00:00Z")[0], 422)
check("garbage timestamp rejected", post(timestamp="not-a-date")[0], 422)
check("past timestamp accepted", post(timestamp="2024-01-01T00:00:00Z")[0], 201)
check("timestamp with +05:30 offset converted to UTC",
      post(timestamp="2024-05-01T10:00:00+05:30")[1].get("timestamp"), "2024-05-01T04:30:00.000Z")

print("--- malformed requests ---")
check("invalid JSON body rejected", call("POST", "/api/symptoms", raw=b"{oops")[0], 422)
check("empty body rejected", call("POST", "/api/symptoms", raw=b"")[0], 422)
check("JSON array instead of object rejected", call("POST", "/api/symptoms", [1, 2])[0], 422)
check("wrong HTTP method on POST route -> 405", call("PUT", "/api/symptoms", {})[0], 405)
check("unknown route -> 404", call("GET", "/api/nope")[0], 404)

print("--- retrieval & sorting ---")
code, rows = call("GET", f"/api/patients/{PID}/symptoms")
check("GET returns 200", code, 200)
stamps = [r["timestamp"] for r in rows]
check("results sorted oldest-first by timestamp", stamps == sorted(stamps), True)
check("backdated entry sorted before newer ones", stamps[0], "2024-01-01T00:00:00.000Z")
_, desc = call("GET", f"/api/patients/{PID}/symptoms?order=desc")
check("order=desc is the exact reverse", [r["id"] for r in desc], [r["id"] for r in reversed(rows)])
check("order=sideways rejected", call("GET", f"/api/patients/{PID}/symptoms?order=sideways")[0], 422)
check("unknown patient -> 200 and empty list", call("GET", "/api/patients/never-seen/symptoms"), (200, []))
check("bad patient id in URL rejected", call("GET", "/api/patients/bad%20id/symptoms")[0], 422)
check("rejected inputs stored nothing (no empty/invalid rows)",
      all(r["description"].strip() and 1 <= r["severity"] <= 10 for r in rows), True)

print("--- security ---")
evil = "'); DROP TABLE symptom_logs;--"
check("SQL-injection text stored as plain data", post(description=evil)[0], 201)
_, rows2 = call("GET", f"/api/patients/{PID}/symptoms")
check("table still exists and returns the text verbatim", evil in [r["description"] for r in rows2], True)
xss = "<script>alert(1)</script>"
check("HTML text stored verbatim (escaped by UI)", post(description=xss)[0], 201)
check("patient A cannot see patient B's data", all(r["patient_id"] == PID for r in rows2), True)

print(f"\n{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
