"""Single source of truth for converting composite risk scores (0-100) into severity levels.

Threshold table:
- score < 30.0  -> LOW
- score < 55.0  -> MODERATE
- score < 80.0  -> HIGH
- score >= 80.0 -> CRITICAL
"""

def severity_from_score(score: float) -> str:
    """Derives severity string strictly from composite risk/fatigue score (0-100)."""
    val = float(score)
    if val < 30.0:
        return "LOW"
    elif val < 55.0:
        return "MODERATE"
    elif val < 80.0:
        return "HIGH"
    else:
        return "CRITICAL"
