"""Domain exceptions and RFC 7807 error handler.

Architecture.md §17:
- Domain exceptions raised in services are caught here and converted to
  RFC 7807 problem+json responses with a correlation_id.
- No stack traces, SQL, file paths, or secrets in responses.
- Agents.md §16: global handler converts domain errors to RFC 7807 with correlation_id.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

# ── Domain exceptions ─────────────────────────────────────────────────────────


class AppError(Exception):
    """Base class for all application domain exceptions."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "internal_error"
    title: str = "An unexpected error occurred."

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.title
        super().__init__(self.detail)


class NotFoundError(AppError):
    """Resource not found — always 404 to avoid leaking existence (FR-048)."""

    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"
    title = "The requested resource was not found."


class NotAuthorizedError(AppError):
    """Caller lacks permission for this action."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "forbidden"
    title = "You do not have permission to perform this action."


class UnauthenticatedError(AppError):
    """Caller is not authenticated."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = "unauthenticated"
    title = "Authentication is required."


class ConflictError(AppError):
    """Conflicting state (e.g., scan already running)."""

    status_code = status.HTTP_409_CONFLICT
    code = "conflict"
    title = "The request conflicts with the current state."


class ValidationError(AppError):
    """Business-rule validation failure (distinct from Pydantic schema errors)."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "validation_error"
    title = "The submitted data failed validation."


class NotAuthorizedTargetError(AppError):
    """Repository or provider account is not authorized for testing (FR-003, SEC-3)."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "not_authorized_target"
    title = "This repository or provider account is not authorized for testing."


class ProviderUnavailableError(AppError):
    """Provider could not be reached; result is Unknown (NFR-R2, fail-secure)."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "provider_unavailable"
    title = "The credential provider is currently unavailable."


class ScanIncompleteError(AppError):
    """Scan did not cover all history; history_covered remains false (NT-2)."""

    status_code = status.HTTP_409_CONFLICT
    code = "scan_incomplete"
    title = "The scan did not complete fully; history coverage cannot be claimed."


class EvidenceIntegrityError(AppError):
    """Evidence hash chain is broken (NT-4)."""

    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    code = "evidence_integrity_error"
    title = "Evidence chain integrity check failed."


# ── RFC 7807 helpers ──────────────────────────────────────────────────────────

_BASE_TYPE_URL = "https://securescan.example.test/errors"


def _problem_response(
    status_code: int,
    code: str,
    title: str,
    detail: str,
    correlation_id: str,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"{_BASE_TYPE_URL}/{code}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "correlation_id": correlation_id,
    }
    if extra:
        body.update(extra)
    return JSONResponse(
        content=body,
        status_code=status_code,
        media_type="application/problem+json",
    )


# ── FastAPI exception handlers ────────────────────────────────────────────────


def register_error_handlers(app: FastAPI) -> None:
    """Attach all exception handlers to the FastAPI application.

    Call this in the app factory (main.py).
    """

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        correlation_id = str(uuid.uuid4())
        return _problem_response(
            status_code=exc.status_code,
            code=exc.code,
            title=exc.title,
            detail=exc.detail,
            correlation_id=correlation_id,
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        """Catch-all: never leak stack traces or messages (Architecture.md §17)."""
        correlation_id = str(uuid.uuid4())
        return _problem_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            title="An unexpected error occurred.",
            detail=f"An internal error occurred. Reference: {correlation_id}",
            correlation_id=correlation_id,
        )
