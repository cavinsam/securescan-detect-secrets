"""Pytest configuration and shared fixtures for backend tests.

Tests inject required environment variables so pydantic-settings succeeds
without a real .env file.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

# ── Minimal environment for tests ─────────────────────────────────────────────
# These are obviously fake values — they satisfy the Settings validators
# so the app starts. Never use real credentials here (Agents.md §17 rule 1).
_TEST_ENV = {
    "APP_ENV": "dev",
    "DATABASE_URL": "postgresql+psycopg://cyber137:FAKE_PASSWORD_FOR_TESTS@localhost:5432/cyber137_test",
    "REDIS_URL": "redis://localhost:6379/15",
    "JWT_SECRET": "FAKE_JWT_SECRET_FOR_TESTS_MINIMUM_32_CHARS_LONG",
    "FINGERPRINT_KEY": "FAKE_FINGERPRINT_KEY_FOR_TESTS_MINIMUM_32_CHARS",
    "VAULT_MASTER_KEY": "O+dmredbbbrUP/a7f29mQjY30NnXLqDEMT1FiynTNS0=",
    "ADMIN_INITIAL_PASSWORD": "FAKE_ADMIN_PW_FOR_TESTS",
}


@pytest.fixture(autouse=True)
def _inject_test_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Inject fake env vars for every test so Settings never hits a .env file."""
    for key, value in _TEST_ENV.items():
        monkeypatch.setenv(key, value)
    # Clear cache so Settings re-reads the monkeypatched env.
    from app.core.config import get_settings

    get_settings.cache_clear()


@pytest.fixture()
def client() -> TestClient:
    """Return a synchronous TestClient for the FastAPI app."""
    from app.main import create_app

    return TestClient(create_app(), raise_server_exceptions=True)
