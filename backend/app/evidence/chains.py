"""Append-only evidence and audit hash chains."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.models import AuditLog, Evidence


def _canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def append_evidence(
    db: Session,
    *,
    kind: str,
    entity_type: str,
    entity_id: str,
    payload: dict[str, object],
    actor_id: str | None = None,
) -> Evidence:
    previous = db.scalar(select(Evidence).order_by(Evidence.seq.desc()).limit(1))
    seq = (previous.seq + 1) if previous else 1
    prev_hash = previous.hash if previous else "0" * 64
    created = datetime.now(UTC)
    source = _canonical(payload)
    digest = hashlib.sha256(
        f"{prev_hash}|{source}|{kind}|{entity_id}|{created.isoformat()}".encode()
    ).hexdigest()
    row = Evidence(
        seq=seq,
        kind=kind,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload,
        actor_id=actor_id,
        prev_hash=prev_hash,
        hash=digest,
        created_at=created,
    )
    db.add(row)
    db.flush()
    return row


def append_audit(
    db: Session,
    *,
    actor_id: str | None,
    actor_role: str | None,
    action: str,
    entity_type: str,
    entity_id: str,
    before: dict[str, object] | None = None,
    after: dict[str, object] | None = None,
    ip: str | None = None,
) -> AuditLog:
    previous = db.scalar(select(AuditLog).order_by(AuditLog.seq.desc()).limit(1))
    seq = (previous.seq + 1) if previous else 1
    prev_hash = previous.hash if previous else "0" * 64
    created = datetime.now(UTC)
    source = _canonical(
        {"actor": actor_id, "action": action, "entity": entity_id, "before": before, "after": after}
    )
    digest = hashlib.sha256(f"{prev_hash}|{source}|{created.isoformat()}".encode()).hexdigest()
    row = AuditLog(
        seq=seq,
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        ip=ip,
        before=before,
        after=after,
        prev_hash=prev_hash,
        hash=digest,
        created_at=created,
    )
    db.add(row)
    db.flush()
    return row


def verify_evidence(db: Session) -> bool:
    rows = list(db.scalars(select(Evidence).order_by(Evidence.seq)))
    previous = "0" * 64
    for row in rows:
        if row.prev_hash != previous:
            return False
        source = _canonical(row.payload)
        digest = hashlib.sha256(
            f"{previous}|{source}|{row.kind}|{row.entity_id}|{row.created_at.isoformat()}".encode()
        ).hexdigest()
        if row.hash != digest:
            return False
        previous = row.hash
    return True
