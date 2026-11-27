"""FastAPI application factory.

Agents.md §5 / Architecture.md §4:
- App is constructed via a factory function so it can be tested in isolation.
- Logging is configured before the app is built.
- Error handlers are registered globally (RFC 7807, Architecture.md §17).
- Routers are mounted under /api/v1.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.auth import router as auth_router
from app.api.v1.findings import router as findings_router
from app.api.v1.governance import router as governance_router
from app.api.v1.health import router as health_router
from app.api.v1.repositories import router as repositories_router
from app.api.v1.scans import router as scans_router
from app.api.v1.teams_users import router as teams_users_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging, get_logger

_logger = get_logger(__name__)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Application lifespan — startup and shutdown logic."""
    settings = get_settings()
    configure_logging(
        log_level="DEBUG" if settings.is_dev else "INFO",
        json_logs=not settings.is_dev,
    )
    _logger.info("application_starting", env=settings.app_env)
    yield
    _logger.info("application_stopping")


def create_app() -> FastAPI:
    """Construct and return the FastAPI application.

    Called by uvicorn via ``app.main:app`` (the module-level ``app`` below).
    """
    settings = get_settings()

    app = FastAPI(
        title="SecureScan API",
        description=(
            "CYBER-137 — Detecting Secrets Across Version Control History and Live Systems"
        ),
        version="0.1.0",
        docs_url="/docs" if settings.is_dev else None,
        redoc_url="/redoc" if settings.is_dev else None,
        openapi_url="/openapi.json" if settings.is_dev else None,
        lifespan=_lifespan,
    )

    # ── CORS (dev only; tightened in lab/demo) ────────────────────────────────
    if settings.is_dev:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[settings.app_base_url],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # ── Error handlers ────────────────────────────────────────────────────────
    register_error_handlers(app)

    # ── Routers ───────────────────────────────────────────────────────────────
    # Health endpoints are mounted at root level (no /api/v1 prefix)
    # so liveness/readiness probes work without auth.
    app.include_router(health_router)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(repositories_router, prefix="/api/v1")
    app.include_router(scans_router, prefix="/api/v1")
    app.include_router(findings_router, prefix="/api/v1")
    app.include_router(governance_router, prefix="/api/v1")
    app.include_router(teams_users_router, prefix="/api/v1")

    return app


# Module-level app instance — used by uvicorn: uvicorn app.main:app
app = create_app()
