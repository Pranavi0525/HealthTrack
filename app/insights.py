"""Provider-facing summary. Pure functions, so they are easy to test and explain."""
from statistics import mean


def trend(severities: list[int]) -> str:
    """Compare the later half with the earlier half (oldest first; middle value skipped)."""
    if len(severities) < 4:
        return "not enough data"
    half = len(severities) // 2
    change = mean(severities[-half:]) - mean(severities[:half])
    if change >= 1:
        return "worsening"
    return "improving" if change <= -1 else "stable"


def summarize(entries: list[dict]) -> list[dict]:
    """entries must be oldest first. 'Head  Ache' and 'head ache' are one symptom."""
    groups: dict[str, list[int]] = {}
    for e in entries:
        name = " ".join(e["description"].lower().split())
        groups.setdefault(name, []).append(e["severity"])
    return [
        {"symptom": name, "count": len(s), "average": round(mean(s), 1),
         "highest": max(s), "latest": s[-1], "trend": trend(s)}
        for name, s in sorted(groups.items())
    ]


def to_csv_safe(text: str) -> str:
    """Stop spreadsheets from running user text as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text
