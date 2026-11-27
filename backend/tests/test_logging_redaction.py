
"""Unit tests for the secret-redaction logging processor.

Agents.md §17 rule 4 + user approval 2026-10-26:
- Redaction works by key name (password, token, secret, etc.)
- Redaction works by value pattern (gh tokens, AWS keys, etc.)
- A planted FAKE secret never appears in log output (AC-P3).
"""

from __future__ import annotations

import pytest
import structlog

from app.core.logging import (
    _REDACTED,
    _redact_dict,
    _secret_redaction_processor,
    configure_logging,
)

# ── Key-name redaction tests ───────────────────────────────────────────────────


class TestKeyNameRedaction:
    """Fields whose key matches a sensitive name must be redacted."""

    @pytest.mark.parametrize(
        "key",
        [
            "password",
            "passwd",
            "secret",
            "token",
            "api_key",
            "apikey",
            "api-key",
            "authorization",
            "auth",
            "jwt",
            "fingerprint_key",
            "vault_key",
            "private_key",
            "credential",
            "access_key",
            "refresh_token",
            "session_key",
            "signing_key",
            "encryption_key",
            "master_key",
            "hmac_key",
            "smtp_password",
            "webhook_secret",
            # Case-insensitive variants
            "PASSWORD",
            "Token",
            "API_KEY",
        ],
    )
    def test_sensitive_key_is_redacted(self, key: str) -> None:
        """Any field with a sensitive key name must be replaced with [REDACTED]."""
        event = {key: "super-secret-value-that-must-not-appear"}
        result = _redact_dict(event)
        assert result[key] == _REDACTED, f"Key '{key}' was not redacted"

    def test_non_sensitive_key_is_not_redacted(self) -> None:
        """Innocent fields must pass through unchanged."""
        event = {"status": "ok", "scan_id": "abc123", "count": 42}
        result = _redact_dict(event.copy())
        assert result["status"] == "ok"
        assert result["scan_id"] == "abc123"
        assert result["count"] == 42

    def test_nested_sensitive_key_is_redacted(self) -> None:
        """Nested dicts with sensitive keys are also redacted."""
        event = {"outer": {"inner_password": "hidden"}}
        result = _redact_dict(event)
        assert result["outer"]["inner_password"] == _REDACTED

    def test_list_containing_secrets_is_redacted(self) -> None:
        """Lists and nested sequences containing secrets must have elements redacted."""
        event = {
            "items": [
                "ghp_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
                "normal_string",
                {"api_key": "secret123"},
            ]
        }
        result = _redact_dict(event)
        assert result["items"][0] == _REDACTED
        assert result["items"][1] == "normal_string"
        assert result["items"][2]["api_key"] == _REDACTED


# ── Value-pattern redaction tests ──────────────────────────────────────────────


class TestValuePatternRedaction:
    """Values that look like secrets must be redacted even if the key is innocent."""

    @pytest.mark.parametrize(
        "value,description",
        [
            ("ghp_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", "GitHub personal access token"),
            ("gho_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", "GitHub OAuth token"),
            ("ghs_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", "GitHub secret token"),
            ("AKIAIOSFODNN7EXAMPLE", "AWS access key ID (example from docs)"),
            ("FAKE_STRIPE_LIVE_KEY_FOR_REDACTION_TEST", "Stripe live secret key"),
            ("FAKE_STRIPE_TEST_KEY_FOR_REDACTION_TEST", "Stripe test secret key"),
            (
                "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.doNotLeakSig",
                "JWT token",
            ),
            ("-----BEGIN RSA PRIVATE KEY-----", "PEM RSA private key header"),
            ("Bearer AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABBBBBBBB", "Bearer token header"),
        ],
    )
    def test_secret_looking_value_is_redacted(self, value: str, description: str) -> None:
        """Secret-looking values must be redacted regardless of key name (AC-P3)."""
        event = {"message": f"Found credential: {value}"}
        result = _secret_redaction_processor(None, "info", event)
        assert value not in str(
            result.get("message", "")
        ), f"{description}: value was NOT redacted in log output"


# ── End-to-end log output test ─────────────────────────────────────────────────


class TestLogOutputContainsNoPlantedSecret:
    """The planted FAKE secret must never appear in any log output (AC-P3).

    This is the primary acceptance test for the redaction requirement.
    """

    PLANTED_SECRET = "ghp_FAKE_PLANTED_SECRET_FOR_LOG_REDACTION_TEST_12345"  # synthetic

    def test_planted_github_token_never_appears_in_log_output(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Log a message containing a planted FAKE GitHub token; assert it is absent."""
        configure_logging(log_level="DEBUG", json_logs=False)
        logger = structlog.get_logger("test.redaction")

        # Log the planted secret in several positions
        logger.info(
            "Scan completed",
            token=self.PLANTED_SECRET,  # key-name hit
            repo="owner/repo",
        )
        logger.warning(
            f"Raw credential found: {self.PLANTED_SECRET}",  # value in message
        )
        logger.debug(
            "Provider response",
            authorization=f"Bearer {self.PLANTED_SECRET}",  # key-name + value
        )

        captured = capsys.readouterr()
        full_output = captured.out + captured.err

        assert self.PLANTED_SECRET not in full_output, (
            "SECURITY FAILURE: planted secret appeared in log output! "
            f"The string '{self.PLANTED_SECRET}' must never appear in logs."
        )

    def test_planted_aws_key_never_appears_in_log_output(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Log a planted FAKE AWS access key; assert it is absent from output."""
        # Synthetic: AWS-style format but clearly fake (not a real key)
        planted_aws_key = "AKIAFAKEKEY00FORTEST"  # synthetic
        configure_logging(log_level="DEBUG", json_logs=False)
        logger = structlog.get_logger("test.redaction")

        logger.info("AWS key encountered", access_key=planted_aws_key)
        logger.warning(f"Key in message: {planted_aws_key}")

        captured = capsys.readouterr()
        full_output = captured.out + captured.err

        assert (
            planted_aws_key not in full_output
        ), f"SECURITY FAILURE: planted AWS key '{planted_aws_key}' appeared in log output!"
