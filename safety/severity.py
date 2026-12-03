"""Safety status classification helpers."""

SAFE = "safe"
WARNING = "warning"
CRITICAL = "critical"

SEVERITY_RANK = {SAFE: 0, WARNING: 1, CRITICAL: 2}


def escalate(current: str, incoming: str) -> str:
    """Return the higher of two severity levels."""
    if SEVERITY_RANK.get(incoming, 0) > SEVERITY_RANK.get(current, 0):
        return incoming
    return current


def from_events(severities: list[str]) -> str:
    """Derive overall status from a list of event severities."""
    if not severities:
        return SAFE
    if CRITICAL in severities:
        return CRITICAL
    if WARNING in severities:
        return WARNING
    return SAFE
