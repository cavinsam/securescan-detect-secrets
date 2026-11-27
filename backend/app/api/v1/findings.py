"""Findings, validation, remediation and reveal APIs."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_team_role
from app.core.database import get_db
from app.core.errors import NotAuthorizedTargetError, NotFoundError, ValidationError
from app.evidence.chains import append_audit, append_evidence, verify_evidence
from app.models.models import (
    Evidence,
    Finding,
    FindingLocation,
    RemediationAction,
    Repository,
    RevealEvent,
    TeamMember,
    User,
    ValidationResult,
    VerificationResult,
)
from app.providers.mock import MockProvider
from app.risk.scoring import compute_risk

router = APIRouter(prefix="/findings", tags=["findings"])


def _owning_team(db: Session, finding: Finding) -> str:
    repo = db.get(Repository, finding.repository_id)
    if repo is None:
        raise NotFoundError()
    return repo.team_id


def _can_view(db: Session, user: User, finding: Finding) -> bool:
    team_id = _owning_team(db, finding)
    if user.role.name in ("auditor", "platform_admin"):
        return user.role.name == "auditor"
    return (
        db.scalar(
            select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user.id)
        )
        is not None
    )


@router.get("")
def list_findings(
    page: int = 1,
    page_size: int = 25,
    severity: str | None = None,
    validity: str | None = None,
    status: str | None = None,
    repository_id: str | None = None,
    historical_only: bool | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    memberships = list(db.scalars(select(TeamMember).where(TeamMember.user_id == user.id)))
    team_ids = [member.team_id for member in memberships]
    repo_ids = (
        [row.id for row in db.scalars(select(Repository).where(Repository.team_id.in_(team_ids)))]
        if team_ids
        else []
    )
    query = select(Finding)
    if user.role.name not in ("auditor",):
        query = query.where(Finding.repository_id.in_(repo_ids))
    if severity:
        query = query.where(Finding.severity == severity)
    if validity:
        query = query.where(Finding.validity_status == validity)
    if status:
        query = query.where(Finding.workflow_status == status)
    if repository_id:
        query = query.where(Finding.repository_id == repository_id)
    if historical_only is not None:
        query = query.where(Finding.in_history == True, Finding.in_head == (not historical_only))  # noqa: E712
    rows = list(db.scalars(query.order_by(Finding.created_at.desc())))
    if q:
        rows = [
            row
            for row in rows
            if q.lower() in row.fingerprint.lower() or q.lower() in row.masked_preview.lower()
        ]
    start = (page - 1) * page_size
    items = [
        {
            "id": row.id,
            "repository_id": row.repository_id,
            "fingerprint": f"fp:{row.fingerprint[:12]}…",
            "masked_preview": row.masked_preview,
            "secret_type": row.secret_type,
            "severity": row.severity,
            "validity_status": row.validity_status,
            "workflow_status": row.workflow_status,
            "in_head": row.in_head,
            "in_history": row.in_history,
            "risk_score": row.risk_score,
        }
        for row in rows[start : start + page_size]
    ]
    return {"items": items, "page": page, "page_size": page_size, "total": len(rows)}


@router.get("/{finding_id}")
def get_finding(
    finding_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> dict:
    finding = db.get(Finding, finding_id)
    if finding is None or not _can_view(db, user, finding):
        raise NotFoundError()
    locations = list(
        db.scalars(select(FindingLocation).where(FindingLocation.finding_id == finding.id))
    )
    validations = list(
        db.scalars(
            select(ValidationResult)
            .where(ValidationResult.finding_id == finding.id)
            .order_by(ValidationResult.checked_at.desc())
        )
    )
    return {
        "id": finding.id,
        "repository_id": finding.repository_id,
        "fingerprint": f"fp:{finding.fingerprint[:12]}…",
        "masked_preview": finding.masked_preview,
        "secret_type": finding.secret_type,
        "severity": finding.severity,
        "risk_score": finding.risk_score,
        "risk_breakdown": finding.risk_breakdown,
        "in_head": finding.in_head,
        "in_history": finding.in_history,
        "historical_only": finding.in_history and not finding.in_head,
        "validity_status": finding.validity_status,
        "validity_checked_at": finding.validity_checked_at,
        "workflow_status": finding.workflow_status,
        "remediation_verified": finding.remediation_verified,
        "locations": [
            {
                "file_path": row.file_path,
                "line_start": row.line_start,
                "line_end": row.line_end,
                "context_masked": row.context_masked,
                "engine": row.engine,
            }
            for row in locations
        ],
        "validity_history": [
            {"status": row.status, "reason_code": row.reason_code, "checked_at": row.checked_at}
            for row in validations
        ],
    }


class StatusUpdate(BaseModel):
    status: str
    reason: str | None = None


@router.patch("/{finding_id}/status")
def update_status(
    finding_id: str,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
) -> dict:
    user, _ = auth
    finding = db.get(Finding, finding_id)
    if finding is None or not _can_view(db, user, finding):
        raise NotFoundError()
    allowed = {"open", "in_review", "remediating", "false_positive", "accepted_risk", "reopened"}
    if payload.status not in allowed:
        raise ValidationError("This status is managed elsewhere or is invalid.")
    if payload.status in {"false_positive", "accepted_risk"} and (
        not payload.reason or len(payload.reason.strip()) < 10
    ):
        raise ValidationError("A reason of at least 10 characters is required.")
    before = finding.workflow_status
    finding.workflow_status = payload.status
    if payload.status == "false_positive":
        finding.validity_status = "inactive"
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="finding_status_changed",
        entity_type="finding",
        entity_id=finding.id,
        before={"status": before},
        after={"status": payload.status, "reason": payload.reason},
    )
    db.commit()
    return {"id": finding.id, "workflow_status": finding.workflow_status}


@router.post("/{finding_id}/validate")
def validate_finding(
    finding_id: str,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
):
    user, _ = auth
    finding = db.get(Finding, finding_id)
    if finding is None or not _can_view(db, user, finding):
        raise NotFoundError()
    provider = MockProvider()
    result = provider.validate(finding.fingerprint)
    finding.validity_status = result.status
    finding.validity_checked_at = datetime.now(UTC)
    row = ValidationResult(
        finding_id=finding.id,
        adapter_id=provider.provider_id,
        adapter_version=provider.version,
        status=result.status,
        reason_code=result.reason_code,
        response_summary_redacted=result.response_summary,
        duration_ms=12,
    )
    db.add(row)
    finding.risk_score, finding.severity, finding.risk_breakdown = compute_risk(
        result.status,
        finding.category,
        float(finding.confidence),
        finding.in_head,
        len(finding.engines),
    )
    append_evidence(
        db,
        kind="validation",
        entity_type="finding",
        entity_id=finding.id,
        payload={
            "status": result.status,
            "reason_code": result.reason_code,
            "adapter": provider.provider_id,
        },
        actor_id=user.id,
    )
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="finding_validated",
        entity_type="finding",
        entity_id=finding.id,
        after={"status": result.status},
    )
    db.commit()
    return {"finding_id": finding.id, "status": result.status, "reason_code": result.reason_code}


class RemediationRequest(BaseModel):
    action: str = Field(pattern="^(rotate|revoke)$")
    confirmation: str


@router.post("/{finding_id}/remediate")
def remediate_finding(
    finding_id: str,
    payload: RemediationRequest,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
) -> dict:
    user, _ = auth
    finding = db.get(Finding, finding_id)
    if finding is None or not _can_view(db, user, finding):
        raise NotFoundError()
    repo = db.get(Repository, finding.repository_id)
    if repo is None or not repo.authorized_for_testing:
        raise NotAuthorizedTargetError("Remediation requires an authorized sandbox repository.")
    if finding.validity_status != "active":
        raise ValidationError("Only a confirmed Active credential may be remediated.")
    if payload.confirmation != "ROTATE":
        raise ValidationError("Type ROTATE to confirm remediation.")
    provider = MockProvider()
    result = provider.rotate(finding.fingerprint)
    action = RemediationAction(
        finding_id=finding.id,
        action=payload.action,
        provider_id=provider.provider_id,
        requested_by=user.id,
        status="succeeded",
        provider_response_redacted=result.response_summary,
        confirmed_at=datetime.now(UTC),
    )
    db.add(action)
    db.flush()
    finding.workflow_status = "remediating"
    append_evidence(
        db,
        kind="rotation",
        entity_type="finding",
        entity_id=finding.id,
        payload={"action": payload.action, "provider": provider.provider_id, "status": "succeeded"},
        actor_id=user.id,
    )
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="remediation_executed",
        entity_type="finding",
        entity_id=finding.id,
        after={"action": payload.action, "provider": provider.provider_id},
    )
    db.commit()
    return {"id": action.id, "status": "succeeded", "verified": False}


@router.post("/{finding_id}/verify")
def verify_finding(
    finding_id: str, db: Session = Depends(get_db), auth=Depends(require_team_role("team_admin"))
) -> dict:
    user, _ = auth
    finding = db.get(Finding, finding_id)
    if finding is None or not _can_view(db, user, finding):
        raise NotFoundError()
    action = db.scalar(
        select(RemediationAction)
        .where(RemediationAction.finding_id == finding.id)
        .order_by(RemediationAction.requested_at.desc())
    )
    if action is None:
        raise ValidationError("A remediation action must exist before verification.")
    result = MockProvider().verify_revoked(finding.fingerprint)
    passed = result.status == "inactive"
    verification = VerificationResult(
        remediation_action_id=action.id,
        kind="old_credential_dead",
        passed=passed,
        reason_code=result.reason_code,
    )
    db.add(verification)
    finding.remediation_verified = passed
    finding.validity_status = "inactive" if passed else finding.validity_status
    finding.workflow_status = "remediated_verified" if passed else "remediating"
    append_evidence(
        db,
        kind="verification",
        entity_type="finding",
        entity_id=finding.id,
        payload={
            "passed": passed,
            "reason_code": result.reason_code,
            "verification_path": "independent",
        },
        actor_id=user.id,
    )
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="remediation_verified" if passed else "remediation_verification_failed",
        entity_type="finding",
        entity_id=finding.id,
        after={"passed": passed},
    )
    db.commit()
    return {"finding_id": finding.id, "passed": passed, "workflow_status": finding.workflow_status}


class RevealRequest(BaseModel):
    reason: str = Field(min_length=10, max_length=2000)
    password: str = Field(min_length=1, max_length=256)


@router.post("/{finding_id}/reveal")
def reveal(
    finding_id: str,
    payload: RevealRequest,
    request: Request,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, _ = auth
    finding = db.get(Finding, finding_id)
    if finding is None or not _can_view(db, user, finding):
        raise NotFoundError()
    team_id = _owning_team(db, finding)
    membership = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user.id,
            TeamMember.team_role == "team_admin",
        )
    )
    if membership is None:
        raise NotFoundError()
    from app.core.security import verify_password

    if not verify_password(payload.password, user.password_hash):
        raise ValidationError("Password re-entry was unsuccessful.")
    db.add(
        RevealEvent(team_id=team_id, finding_id=finding.id, actor_id=user.id, reason=payload.reason)
    )
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="secret_reveal",
        entity_type="finding",
        entity_id=finding.id,
        after={"reason": payload.reason, "team_id": team_id},
        ip=request.client.host if request.client else None,
    )
    db.commit()
    return {
        "masked_preview": finding.masked_preview,
        "expires_in_seconds": 30,
        "message": "Plaintext reveal is unavailable until the credential vault is populated.",
    }


@router.get("/{finding_id}/evidence")
def finding_evidence(
    finding_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    finding = db.get(Finding, finding_id)
    if finding is None or not _can_view(db, user, finding):
        raise NotFoundError()
    evidence_rows = list(
        db.scalars(select(Evidence).where(Evidence.entity_id == finding.id).order_by(Evidence.seq))
    )
    return {
        "finding_id": finding.id,
        "chain_valid": verify_evidence(db),
        "items": [
            {
                "kind": row.kind,
                "payload": row.payload,
                "hash": row.hash,
                "created_at": row.created_at,
            }
            for row in evidence_rows
        ],
    }
