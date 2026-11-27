"""Unit tests for application settings (core/config.py).

Validates fail-fast behaviour, placeholder rejection, and extra=ignore.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


class TestSettingsMissingRequired:
    """App must refuse to start when required variables are absent."""

    def test_missing_database_url_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("DATABASE_URL", raising=False)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)  # type: ignore[call-arg]

    def test_missing_jwt_secret_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("JWT_SECRET", raising=False)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)  # type: ignore[call-arg]


class TestPlaceholderRejection:
    """Placeholder values in secrets must be rejected at startup in non-dev envs (SEC-6)."""

    def test_change_me_in_jwt_secret_raises_in_lab(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("APP_ENV", "lab")
        monkeypatch.setenv("JWT_SECRET", "CHANGE_ME_LONG_RANDOM_STRING_MIN_32_CHARS")
        with pytest.raises(ValidationError, match="placeholder"):
            Settings(_env_file=None)  # type: ignore[call-arg]

    def test_placeholder_in_fingerprint_key_raises_in_demo(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("APP_ENV", "demo")
        monkeypatch.setenv("FINGERPRINT_KEY", "PLACEHOLDER_FINGERPRINT_KEY_VALUE_HERE")
        with pytest.raises(ValidationError, match="placeholder"):
            Settings(_env_file=None)  # type: ignore[call-arg]

    def test_change_me_in_admin_password_raises_in_lab(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("APP_ENV", "lab")
        monkeypatch.setenv("ADMIN_INITIAL_PASSWORD", "CHANGE_ME_MIN_12_CHARS")
        with pytest.raises(ValidationError, match="placeholder"):
            Settings(_env_file=None)  # type: ignore[call-arg]


class TestExtraIgnore:
    """Extra env vars must be silently ignored (extra=ignore)."""

    def test_unknown_env_var_is_ignored(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SOME_RANDOM_UNKNOWN_VAR", "value")
        # Should not raise
        s = Settings(_env_file=None)  # type: ignore[call-arg]
        assert s.app_env == "dev"


class TestProviderAllowlist:
    """provider_allowlist property parses comma-separated hosts."""

    def test_single_host(self) -> None:
        s = Settings(_env_file=None)  # type: ignore[call-arg]
        # Default in test env has api.mock-provider.local from _TEST_ENV
        assert isinstance(s.provider_allowlist, list)

    def test_comma_separated_hosts(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("PROVIDER_ALLOWLIST_HOSTS", "host1.local, host2.local")
        s = Settings(_env_file=None)  # type: ignore[call-arg]
        assert s.provider_allowlist == ["host1.local", "host2.local"]
