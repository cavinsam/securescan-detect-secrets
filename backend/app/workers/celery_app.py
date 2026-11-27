"""Celery application and task skeleton.

Architecture.md §14 — Queue design:
  scan / validate / remediate / notify / maintenance / eval queues.

Stage 1 provides: the Celery app itself and one health/ping task.
Real tasks (scan_task, validate_finding, etc.) are added in stages 5-9.

Rules (Agents.md §19):
- Tasks are idempotent and carry IDs only (never secrets).
- Workers are thin: they call services; business logic lives in services.
- Tasks use acks_late=True and retry with exponential backoff + jitter.
"""

from __future__ import annotations

import os

from celery import Celery

# Read REDIS_URL directly from the environment; pydantic-settings is not used
# here to avoid circular imports and to keep the Celery config lightweight.
_REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "cyber137",
    broker=_REDIS_URL,
    backend=_REDIS_URL,
)

celery_app.conf.update(
    # ── Serialization ─────────────────────────────────────────────────────────
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # ── Reliability ───────────────────────────────────────────────────────────
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # ── Queues ────────────────────────────────────────────────────────────────
    task_default_queue="default",
    task_queues={
        "scan": {"exchange": "scan", "routing_key": "scan"},
        "validate": {"exchange": "validate", "routing_key": "validate"},
        "remediate": {"exchange": "remediate", "routing_key": "remediate"},
        "notify": {"exchange": "notify", "routing_key": "notify"},
        "maintenance": {"exchange": "maintenance", "routing_key": "maintenance"},
        "eval": {"exchange": "eval", "routing_key": "eval"},
    },
    # ── Result expiry ─────────────────────────────────────────────────────────
    result_expires=3600,
    # ── Time limits ───────────────────────────────────────────────────────────
    task_soft_time_limit=3600,
    task_time_limit=3660,
    # ── Worker ────────────────────────────────────────────────────────────────
    worker_prefetch_multiplier=1,  # one task at a time per worker process
    # ── Beat schedule (maintenance tasks) ─────────────────────────────────────
    beat_schedule={
        "verify-evidence-chain": {
            "task": "app.workers.celery_app.verify_evidence_chain",
            "schedule": 3600.0,  # every hour; NT-4
            "options": {"queue": "maintenance"},
        },
    },
)


# ── Tasks ─────────────────────────────────────────────────────────────────────


@celery_app.task(
    name="app.workers.celery_app.health_ping",
    bind=True,
    max_retries=0,
    queue="default",
)
def health_ping(self: object) -> dict[str, str]:  # type: ignore[override]
    """Health check task — used to verify the worker is reachable.

    Returns:
        dict with status "pong".
    """
    return {"status": "pong"}


@celery_app.task(
    name="app.workers.celery_app.verify_evidence_chain",
    bind=True,
    max_retries=3,
    queue="maintenance",
    acks_late=True,
)
def verify_evidence_chain(self: object) -> dict[str, str]:  # type: ignore[override]
    """Scheduled task: verify the evidence hash chain (NT-4).

    Full implementation in stage 9 (evidence module).
    Returns a placeholder status for stage 1.
    """
    # TODO(stage-9): call evidence.verifier.verify_chain() (FR-039, NT-4)
    return {"status": "not_yet_implemented", "stage": "1"}
