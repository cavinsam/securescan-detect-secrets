"""Mock provider adapter for safe presentation and tests."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderResult:
    status: str
    reason_code: str
    response_summary: dict[str, str]


class MockProvider:
    provider_id = "mock"
    version = "1"

    def validate(self, fingerprint: str, configured_status: str = "active") -> ProviderResult:
        status = (
            configured_status
            if configured_status in ("active", "inactive", "unknown")
            else "unknown"
        )
        reason = "ok" if status != "unknown" else "ambiguous"
        return ProviderResult(
            status=status,
            reason_code=reason,
            response_summary={"provider": "mock", "fingerprint": fingerprint[:12]},
        )

    def rotate(self, fingerprint: str) -> ProviderResult:
        return ProviderResult(
            status="active",
            reason_code="revoked",
            response_summary={
                "provider": "mock",
                "result": "rotation_accepted",
                "fingerprint": fingerprint[:12],
            },
        )

    def verify_revoked(self, fingerprint: str) -> ProviderResult:
        return ProviderResult(
            status="inactive",
            reason_code="ok",
            response_summary={
                "provider": "mock",
                "result": "old_credential_inactive",
                "fingerprint": fingerprint[:12],
            },
        )
