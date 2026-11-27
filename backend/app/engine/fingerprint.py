"""Fingerprint and masking helpers."""

from __future__ import annotations

import hashlib
import hmac

from app.core.config import get_settings


def fingerprint(value: str) -> str:
    """Return an HMAC-SHA256 fingerprint; never return the plaintext."""
    key = get_settings().fingerprint_key.encode("utf-8")
    return hmac.new(key, value.encode("utf-8"), hashlib.sha256).hexdigest()


def mask_secret(value: str) -> str:
    """Return a minimally informative masked preview."""
    if len(value) <= 8:
        return "*" * len(value)
    prefix = value[:4]
    suffix = value[-2:]
    return f"{prefix}{'*' * 12}{suffix}"
