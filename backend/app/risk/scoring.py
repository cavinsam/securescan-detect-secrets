"""Finding risk and severity scoring."""

from __future__ import annotations

TYPE_WEIGHTS = {
    "private_key": 1.0,
    "api_key_secret": 0.8,
    "authentication": 0.8,
    "database": 0.7,
    "password": 0.6,
    "generic": 0.4,
    "username": 0.2,
    "other": 0.1,
}


def compute_risk(
    validity: str, category: str, confidence: float, in_head: bool, engine_count: int
) -> tuple[int, str, dict[str, float]]:
    validity_weight = {"active": 1.0, "unknown": 0.55, "not_checked": 0.45, "inactive": 0.10}[
        validity
    ]
    type_weight = TYPE_WEIGHTS.get(category, 0.1)
    exposure = 0.7 if in_head else 0.5
    corroboration = 0.4 if engine_count == 1 else 0.8 if engine_count == 2 else 1.0
    breakdown = {
        "validity": validity_weight * 40,
        "secret_type": type_weight * 20,
        "confidence": confidence * 15,
        "exposure": exposure * 15,
        "corroboration": corroboration * 10,
    }
    score = min(100, round(sum(breakdown.values())))
    if score >= 80:
        severity = "critical"
    elif score >= 60:
        severity = "high"
    elif score >= 40:
        severity = "medium"
    elif score >= 20:
        severity = "low"
    else:
        severity = "info"
    return score, severity, breakdown
