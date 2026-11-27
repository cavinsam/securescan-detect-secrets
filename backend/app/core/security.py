"""Authentication, password hashing and JWT helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from jose import JWTError, jwt

from app.core.config import get_settings

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a password with Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify an Argon2id password hash."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, ValueError):
        return False


def create_access_token(subject: str, team_ids: list[str] | None = None) -> str:
    """Create a short-lived access token."""
    settings = get_settings()
    expires = datetime.now(UTC) + timedelta(minutes=15)
    payload = {"sub": subject, "exp": expires, "type": "access", "teams": team_ids or []}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, object]:
    """Decode an access token or raise JWTError."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except JWTError as exc:
        raise ValueError("invalid or expired access token") from exc
    if payload.get("type") != "access":
        raise ValueError("invalid access token type")
    return payload
