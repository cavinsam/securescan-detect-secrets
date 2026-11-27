"""Health check endpoints.

Architecture.md §16:
  GET /health/live  — liveness: is the process running?
  GET /health/ready — readiness: can it serve traffic (DB + Redis reachable)?

FR-042: system shall expose health/telemetry indicators.
"""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health/live",
    summary="Liveness probe",
    response_description="Process is alive",
    status_code=status.HTTP_200_OK,
)
async def liveness() -> JSONResponse:
    """Return 200 when the process is running.

    Used by Docker / k8s liveness probes.
    """
    return JSONResponse({"status": "ok"})


@router.get(
    "/health/ready",
    summary="Readiness probe",
    response_description="Application is ready to serve traffic",
    status_code=status.HTTP_200_OK,
)
async def readiness() -> JSONResponse:
    """Return readiness for database and Redis dependencies."""
    database_status = "healthy"
    redis_status = "unhealthy"
    try:
        from sqlalchemy import text

        from app.core.database import engine

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        database_status = "unhealthy"
    try:
        from redis import Redis

        from app.core.config import get_settings

        Redis.from_url(get_settings().redis_url, socket_connect_timeout=1).ping()
        redis_status = "healthy"
    except Exception:
        redis_status = "unhealthy"
    ready = database_status == "healthy" and redis_status == "healthy"
    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": "ready" if ready else "degraded",
            "checks": {"database": database_status, "redis": redis_status},
        },
    )
