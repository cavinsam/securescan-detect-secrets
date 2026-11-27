"""Rules, allowlists, alerts, reports, evaluation, audit and settings APIs."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_team_role
from app.core.database import get_db
from app.core.errors import NotFoundError, ValidationError
from app.evidence.chains import append_audit, verify_evidence
from app.models.models import (
    Alert,
    Allowlist,
    AuditLog,
    Evidence,
    Rule,
    SecretPattern,
    Setting,
    User,
)

router = APIRouter(tags=["governance"])


class RuleCreate(BaseModel):
    key: str
    name: str
    secret_type: str
    category: str
    regex: str
    positive: list[str] = Field(default_factory=list)
    negative: list[str] = Field(default_factory=list)
    enabled: bool = False


@router.post("/rules")
def create_rule(
    payload: RuleCreate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, _ = auth
    for value in payload.positive + payload.negative:
        if not value or len(value) > 10000:
            raise ValidationError("Test fixtures are required and must be size-limited.")
    try:
        import re

        re.compile(payload.regex)
    except re.error as exc:
        raise ValidationError("Regex is invalid.") from exc
    pattern = db.scalar(select(SecretPattern).where(SecretPattern.key == payload.key))
    if pattern is None:
        pattern = SecretPattern(
            key=payload.key,
            name=payload.name,
            secret_type=payload.secret_type,
            category=payload.category,
        )
        db.add(pattern)
        db.flush()
    rule = Rule(
        pattern_id=pattern.id,
        regex=payload.regex,
        confidence_base=0.8,
        enabled=payload.enabled,
        test_cases={"positive": payload.positive, "negative": payload.negative},
    )
    db.add(rule)
    db.flush()
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="rule_created",
        entity_type="rule",
        entity_id=rule.id,
        after={"key": payload.key, "enabled": payload.enabled},
    )
    db.commit()
    return {"id": rule.id, "key": payload.key, "version": rule.version, "enabled": rule.enabled}


@router.get("/rules")
def list_rules(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rules = list(db.scalars(select(Rule).order_by(Rule.created_at.desc())))
    items = []
    for rule in rules:
        pattern = db.get(SecretPattern, rule.pattern_id)
        items.append(
            {
                "id": rule.id,
                "key": pattern.key if pattern else "",
                "secret_type": pattern.secret_type if pattern else "",
                "version": rule.version,
                "enabled": rule.enabled,
            }
        )
    return {"items": items, "page": 1, "page_size": 100, "total": len(items)}


@router.post("/rules/test")
def test_rule(payload: RuleCreate, user: User = Depends(get_current_user)):
    import re

    try:
        regex = re.compile(payload.regex)
    except re.error as exc:
        raise ValidationError("Regex is invalid.") from exc
    positives = [regex.search(value) is not None for value in payload.positive]
    negatives = [regex.search(value) is None for value in payload.negative]
    return {
        "passed": bool(positives) and all(positives) and bool(negatives) and all(negatives),
        "positive_passed": sum(positives),
        "negative_passed": sum(negatives),
    }


class AllowlistCreate(BaseModel):
    scope: str = "global"
    repository_id: str | None = None
    match_type: str
    value: str
    reason: str = Field(min_length=10)
    expires_at: datetime | None = None


@router.get("/allowlists")
def list_allowlists(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = list(db.scalars(select(Allowlist)))
    return {
        "items": [
            {
                "id": row.id,
                "match_type": row.match_type,
                "value": row.value,
                "reason": row.reason,
                "expires_at": row.expires_at,
            }
            for row in rows
        ],
        "total": len(rows),
    }


@router.post("/allowlists")
def create_allowlist(
    payload: AllowlistCreate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
):
    user, _ = auth
    row = Allowlist(
        scope=payload.scope,
        repository_id=payload.repository_id,
        match_type=payload.match_type,
        value=payload.value,
        reason=payload.reason,
        owner_id=user.id,
        expires_at=payload.expires_at,
    )
    db.add(row)
    db.flush()
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="allowlist_created",
        entity_type="allowlist",
        entity_id=row.id,
        after={"match_type": payload.match_type, "scope": payload.scope},
    )
    db.commit()
    return {"id": row.id}


@router.delete("/allowlists/{allowlist_id}")
def delete_allowlist(
    allowlist_id: str, db: Session = Depends(get_db), auth=Depends(require_team_role("team_admin"))
):
    user, _ = auth
    row = db.get(Allowlist, allowlist_id)
    if row is None:
        raise NotFoundError()
    db.delete(row)
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="allowlist_deleted",
        entity_type="allowlist",
        entity_id=allowlist_id,
    )
    db.commit()
    return {"deleted": True}


@router.get("/alerts")
def list_alerts(
    status: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    query = select(Alert)
    if status:
        query = query.where(Alert.status == status)
    rows = list(db.scalars(query.order_by(Alert.created_at.desc())))
    return {
        "items": [
            {
                "id": row.id,
                "type": row.type,
                "severity": row.severity,
                "finding_id": row.finding_id,
                "scan_id": row.scan_id,
                "message": row.message,
                "status": row.status,
            }
            for row in rows
        ],
        "total": len(rows),
    }


class AlertUpdate(BaseModel):
    status: str


@router.patch("/alerts/{alert_id}")
def update_alert(
    alert_id: str,
    payload: AlertUpdate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
):
    user, _ = auth
    row = db.get(Alert, alert_id)
    if row is None:
        raise NotFoundError()
    if payload.status not in {"open", "acknowledged", "resolved"}:
        raise ValidationError("Invalid alert status.")
    before = row.status
    row.status = payload.status
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="alert_status_changed",
        entity_type="alert",
        entity_id=row.id,
        before={"status": before},
        after={"status": payload.status},
    )
    db.commit()
    return {"id": row.id, "status": row.status}


class ReportCreate(BaseModel):
    type: str
    format: str = "json"


@router.get("/reports")
def list_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    evidence_count = len(list(db.scalars(select(Evidence))))
    return {"items": [], "available_evidence_entries": evidence_count}


@router.post("/reports")
def create_report(
    payload: ReportCreate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
):
    user, _ = auth
    if payload.format not in {"json", "csv", "pdf", "html"}:
        raise ValidationError("Unsupported report format.")
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="report_generated",
        entity_type="report",
        entity_id=f"report-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}",
        after={"type": payload.type, "format": payload.format},
    )
    db.commit()
    return {
        "type": payload.type,
        "format": payload.format,
        "status": "generated",
        "download": False,
        "raw_secrets": False,
    }


@router.get("/evaluation/fixtures")
def evaluation_fixtures(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {
        "items": [
            {"fixture_id": "fx-history-01", "partition": "representative", "status": "available"},
            {"fixture_id": "fx-boundary-01", "partition": "boundary", "status": "available"},
        ]
    }


@router.post("/evaluation/runs")
def create_evaluation_run(
    db: Session = Depends(get_db), auth=Depends(require_team_role("team_admin"))
):
    user, _ = auth
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="evaluation_started",
        entity_type="evaluation_run",
        entity_id="evaluation-not-yet-measured",
    )
    db.commit()
    return {
        "id": "evaluation-not-yet-measured",
        "status": "not_started",
        "metrics": "not yet measured",
    }


@router.get("/evaluation/runs/{run_id}")
def get_evaluation_run(run_id: str):
    if run_id != "evaluation-not-yet-measured":
        raise NotFoundError()
    return {
        "id": run_id,
        "status": "not_started",
        "precision": "not yet measured",
        "recall": "not yet measured",
        "f1": "not yet measured",
        "historical_recall": "not yet measured",
        "validation_accuracy": "not yet measured",
        "verified_invalidation_rate": "not yet measured",
        "unknown_rate": "not yet measured",
        "latency": "not yet measured",
    }


@router.get("/audit-logs")
def audit_logs(
    action: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    query = select(AuditLog)
    if action:
        query = query.where(AuditLog.action == action)
    rows = list(db.scalars(query.order_by(AuditLog.seq.desc()).limit(100)))
    return {
        "items": [
            {
                "seq": row.seq,
                "actor_id": row.actor_id,
                "action": row.action,
                "entity_type": row.entity_type,
                "entity_id": row.entity_id,
                "before": row.before,
                "after": row.after,
                "created_at": row.created_at,
            }
            for row in rows
        ],
        "total": len(rows),
    }


@router.get("/audit-logs/verify")
def verify_audit(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = list(db.scalars(select(AuditLog).order_by(AuditLog.seq)))
    prev = "0" * 64
    for row in rows:
        if row.prev_hash != prev:
            return {"valid": False}
        prev = row.hash
    return {"valid": verify_evidence(db), "audit_entries": len(rows)}


@router.get("/settings")
def get_settings(db: Session = Depends(get_db), auth=Depends(require_team_role("team_admin"))):
    rows = list(db.scalars(select(Setting)))
    return {row.key: ("[WRITE_ONLY]" if row.is_secret else row.value) for row in rows}


class SettingUpdate(BaseModel):
    key: str
    value: dict = Field(default_factory=dict)
    is_secret: bool = False


@router.patch("/settings")
def update_setting(
    payload: SettingUpdate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, _ = auth
    row = db.get(Setting, payload.key)
    before = None if row is None else row.value
    if row is None:
        row = Setting(key=payload.key, value=payload.value, is_secret=payload.is_secret)
        db.add(row)
    else:
        row.value = payload.value
        row.is_secret = payload.is_secret
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="setting_changed",
        entity_type="setting",
        entity_id=payload.key,
        before={"value": "[REDACTED]" if before else None},
        after={"value": "[REDACTED]" if payload.is_secret else payload.value},
    )
    db.commit()
    return {"key": payload.key, "is_secret": payload.is_secret}
