"""Application settings — loaded from environment variables via pydantic-settings.

Rules (Agents.md §9, Architecture.md §4):
- All config comes from environment variables (or .env in dev).
- App fails fast on startup when a required variable is missing or still a placeholder.
- extra = "ignore": Docker / CI can pass extra env vars without breaking the app
  (approved deviation — user approval 2026-10-26).
- Never log or print the settings object; never expose values in responses.

.env search order (first match wins):
  1. Repository root (d:/SecureScan/.env)
  2. backend/ directory (d:/SecureScan/backend/.env)
  When neither exists (test environment) the file is skipped; env vars are used as-is.
"""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# ── .env resolution ────────────────────────────────────────────────────────────
_HERE = Path(__file__).resolve()  # …/backend/app/core/config.py
_BACKEND_DIR = _HERE.parent.parent.parent  # …/backend/
_REPO_ROOT = _BACKEND_DIR.parent  # …/SecureScan/

_ENV_FILE: Path | None = None
for _candidate in (_REPO_ROOT / ".env", _BACKEND_DIR / ".env"):
    if _candidate.exists():
        _ENV_FILE = _candidate
        break

# ── Placeholder fragments considered insecure ─────────────────────────────────
_PLACEHOLDER_FRAGMENTS = ("CHANGE_ME", "PLACEHOLDER", "PIN_ME", "FAKE_")


class Settings(BaseSettings):
    """Top-level application settings.

    Fields without a default are **required**; the app refuses to start if any
    are absent or still contain placeholder values in non-dev environments.
    """

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE else None,
        env_file_encoding="utf-8",
        extra="ignore",  # approved — user approval 2026-10-26
        case_sensitive=False,
    )

    # ── Core ──────────────────────────────────────────────────────────────────
    app_env: Literal["dev", "lab", "demo"] = "dev"
    app_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"

    # ── Database / Queue ──────────────────────────────────────────────────────
    database_url: str  # required
    redis_url: str = "redis://localhost:6379/0"

    # ── Security keys ─────────────────────────────────────────────────────────
    jwt_secret: str  # required
    fingerprint_key: str  # required
    vault_master_key: str  # required; must be base64(32 bytes)
    session_cookie_secure: bool = False

    # ── Bootstrap ─────────────────────────────────────────────────────────────
    admin_email: str = "admin@example.test"
    admin_initial_password: str  # required

    # ── Scanning ──────────────────────────────────────────────────────────────
    workspace_dir: str = "./.workspaces"
    gitleaks_bin: str = "gitleaks"
    gitleaks_version: str = "PIN_ME"
    trufflehog_bin: str = "trufflehog"
    trufflehog_version: str = "PIN_ME"
    max_file_size_kb: int = 1024
    scan_timeout_seconds: int = 3600

    # ── Providers ─────────────────────────────────────────────────────────────
    provider_allowlist_hosts: str = "api.mock-provider.local"
    mock_provider_enabled: bool = True
    sandbox_provider_token: str = ""  # optional; empty = no real sandbox

    # ── Notifications ─────────────────────────────────────────────────────────
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    alert_webhook_url: str = ""

    # ── Frontend ──────────────────────────────────────────────────────────────
    next_public_api_base_url: str = "http://localhost:8000/api/v1"

    # ── Validators ────────────────────────────────────────────────────────────

    @model_validator(mode="after")
    def _validate_secrets(self) -> Settings:
        """Validate lengths, encoding, and absence of placeholders in non-dev environments."""
        # Minimum-length checks (32 chars)
        min_len = 32
        if len(self.jwt_secret) < min_len:
            raise ValueError(f"JWT_SECRET must be at least {min_len} characters.")
        if len(self.fingerprint_key) < min_len:
            raise ValueError(f"FINGERPRINT_KEY must be at least {min_len} characters.")

        # vault_master_key must be valid base64 that decodes to exactly 32 bytes
        try:
            decoded = base64.b64decode(self.vault_master_key, validate=True)
        except Exception as exc:
            raise ValueError(
                "VAULT_MASTER_KEY must be a valid base64-encoded string "
                "(base64.b64decode failed)."
            ) from exc
        if len(decoded) != 32:
            raise ValueError(
                f"VAULT_MASTER_KEY must decode to exactly 32 bytes (AES-256); "
                f"got {len(decoded)} bytes."
            )

        # Placeholders rejected for ALL secrets when APP_ENV != "dev" (SEC-6)
        if self.app_env != "dev":
            secret_fields = {
                "jwt_secret": self.jwt_secret,
                "fingerprint_key": self.fingerprint_key,
                "vault_master_key": self.vault_master_key,
                "admin_initial_password": self.admin_initial_password,
                "sandbox_provider_token": self.sandbox_provider_token,
            }
            for field_name, secret_val in secret_fields.items():
                if secret_val and any(frag in secret_val for frag in _PLACEHOLDER_FRAGMENTS):
                    raise ValueError(
                        f"Required secret '{field_name}' contains a placeholder value. "
                        f"Set a real value before starting in '{self.app_env}' mode."
                    )

        return self

    @property
    def provider_allowlist(self) -> list[str]:
        """Return allowed provider hosts as a list."""
        return [h.strip() for h in self.provider_allowlist_hosts.split(",") if h.strip()]

    @property
    def is_dev(self) -> bool:
        """True when running in dev mode."""
        return self.app_env == "dev"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings singleton.

    Failures here abort startup with a clear error message.
    """
    return Settings()
