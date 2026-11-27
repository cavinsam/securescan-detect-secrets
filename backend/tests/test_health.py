"""Smoke tests for health endpoints (FR-042, Architecture.md §16)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_liveness_returns_200(client: TestClient) -> None:
    """GET /health/live must return 200 with status=ok."""
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness_returns_200(client: TestClient) -> None:
    """GET /health/ready reports dependency status without leaking secrets."""
    response = client.get("/health/ready")
    assert response.status_code in (200, 503)
    data = response.json()
    assert data["status"] in ("ready", "degraded")
    assert "checks" in data


def test_health_response_contains_no_secrets(client: TestClient) -> None:
    """Health responses must not contain sensitive field values (AC-P3)."""
    for path in ("/health/live", "/health/ready"):
        response = client.get(path)
        body = response.text
        # Verify none of our fake test secrets appear in the response
        assert "FAKE_JWT_SECRET" not in body
        assert "FAKE_FINGERPRINT" not in body
        assert "FAKE_VAULT" not in body
        assert "FAKE_ADMIN" not in body
