"""Provider-facing summary. Pure functions, so they are easy to test and explain."""
import re
from statistics import mean


def trend(severities: list[int]) -> str:
    """Compare the later half with the earlier half (oldest first; middle value skipped)."""
    if len(severities) < 4:
        return "not enough data"
    half = len(severities) // 2
    early, late = mean(severities[:half]), mean(severities[-half:])
    change = late - early
    if change >= 1:
        return "worsening"
    if change <= -1:
        return "improving"
    # A peak well above both ends would otherwise be hidden by the averages.
    return "stable, with a spike" if max(severities) - max(early, late) >= 3 else "stable"


def symptom_key(description: str) -> str:
    """'Head ache', 'head-ache' and 'headache' match. Typos are deliberately not guessed."""
    return re.sub(r"[\s\-_.]+", "", description.lower()) or description


def summarize(entries: list[dict]) -> list[dict]:
    """entries must be oldest first. 'Head  Ache' and 'head ache' are one symptom."""
    groups: dict[str, tuple[str, list[int]]] = {}
    for e in entries:
        name = " ".join(e["description"].lower().split())  # label: first spelling seen
        groups.setdefault(symptom_key(e["description"]), (name, []))[1].append(e["severity"])
    return [
        {"symptom": name, "count": len(s), "average": round(mean(s), 1),
         "highest": max(s), "latest": s[-1], "trend": trend(s)}
        for name, s in sorted(groups.values())
    ]


def to_csv_safe(text: str) -> str:
    """Stop spreadsheets from running user text as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text
