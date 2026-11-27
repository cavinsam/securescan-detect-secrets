from app.risk.scoring import compute_risk


def test_active_outranks_inactive() -> None:
    active_score, _, _ = compute_risk("active", "api_key_secret", 0.96, True, 2)
    inactive_score, _, _ = compute_risk("inactive", "api_key_secret", 0.96, True, 2)
    assert active_score > inactive_score


def test_historical_active_uses_fail_secure_exposure() -> None:
    score, severity, _ = compute_risk("active", "api_key_secret", 0.96, False, 1)
    assert score >= 60
    assert severity in {"high", "critical"}
