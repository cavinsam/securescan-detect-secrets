"""Scan API and native history scan."""

from __future__ import annotations

import subprocess
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_team_role
from app.core.database import get_db
from app.core.errors import NotAuthorizedTargetError, NotFoundError
from app.engine.fingerprint import fingerprint, mask_secret
from app.engine.native import scan_text
from app.evidence.chains import append_audit, append_evidence
from app.models.models import Finding, FindingLocation, Repository, Scan, User
from app.risk.scoring import compute_risk

router = APIRouter(prefix="/scans", tags=["scans"])


class ScanCreate(BaseModel):
    repository_id: str
    type: str = "history"
    engines: list[str] = Field(default_factory=lambda: ["native"])
    all_branches: bool = True


def _git_output(repo_path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo_path), *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=300,
    ).stdout


@router.post("", status_code=202)
def create_scan(
    payload: ScanCreate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
) -> dict:
    user, memberships = auth
    repo = db.get(Repository, payload.repository_id)
    if repo is None:
        raise NotFoundError()
    if (
        not any(member.team_id == repo.team_id for member in memberships)
        and user.role.name != "platform_admin"
    ):
        raise NotFoundError()
    if not repo.authorized_for_testing:
        raise NotAuthorizedTargetError("Repository is not authorized for testing.")
    scan = Scan(
        repository_id=repo.id,
        scan_type=payload.type,
        engines=payload.engines,
        status="running",
        history_covered=False,
        started_at=datetime.now(UTC),
        requested_by=user.id,
    )
    db.add(scan)
    db.flush()

    commits_scanned = 0
    branches_scanned = 0
    files_scanned = 0
    try:
        repo_path = Path(repo.location)
        if repo.source_type == "local_path" and repo_path.exists():
            branches_scanned = max(
                1,
                len(
                    [
                        line
                        for line in _git_output(
                            repo_path, "for-each-ref", "--format=%(refname)", "refs/heads"
                        ).splitlines()
                        if line
                    ]
                ),
            )
            commit_shas = _git_output(repo_path, "rev-list", "--all").splitlines()
            commits_scanned = len(commit_shas)
            for sha in commit_shas:
                for blob in _git_output(
                    repo_path, "ls-tree", "-r", "--name-only", sha
                ).splitlines():
                    files_scanned += 1
                    if files_scanned > 50000:
                        raise RuntimeError("scan file limit reached")
                    try:
                        content = subprocess.run(
                            ["git", "-C", str(repo_path), "show", f"{sha}:{blob}"],
                            check=True,
                            capture_output=True,
                            timeout=30,
                        ).stdout
                        text = content.decode("utf-8", errors="replace")
                    except (subprocess.SubprocessError, UnicodeDecodeError):
                        continue
                    for match in scan_text(text):
                        fp = fingerprint(match.value)
                        finding = db.scalar(
                            select(Finding).where(
                                Finding.repository_id == repo.id, Finding.fingerprint == fp
                            )
                        )
                        if finding is None:
                            score, severity, breakdown = compute_risk(
                                "not_checked",
                                match.category,
                                match.confidence,
                                False,
                                len(payload.engines),
                            )
                            finding = Finding(
                                repository_id=repo.id,
                                scan_first_seen_id=scan.id,
                                fingerprint=fp,
                                secret_type=match.secret_type,
                                category=match.category,
                                confidence=match.confidence,
                                masked_preview=mask_secret(match.value),
                                in_head=False,
                                in_history=True,
                                risk_score=score,
                                severity=severity,
                                risk_breakdown=breakdown,
                                engines=payload.engines,
                            )
                            db.add(finding)
                            db.flush()
                        location = FindingLocation(
                            finding_id=finding.id,
                            file_path=blob[:500],
                            line_start=match.line_start,
                            line_end=match.line_start,
                            branch_refs=["*"],
                            context_masked=text.splitlines()[max(0, match.line_start - 1)][
                                :500
                            ].replace(match.value, mask_secret(match.value)),
                            engine="native",
                        )
                        db.add(location)
            scan.history_covered = True
            scan.status = "completed"
        else:
            scan.status = "degraded"
            scan.error = {
                "code": "workspace_unavailable",
                "detail": "Repository source could not be opened safely.",
            }
    except (subprocess.SubprocessError, OSError, RuntimeError):
        scan.status = "failed"
        scan.error = {
            "code": "scan_failed",
            "detail": "The repository scan could not be completed.",
        }
        append_evidence(
            db,
            kind="scan_completed",
            entity_type="scan",
            entity_id=scan.id,
            payload={"status": "failed", "history_covered": False},
            actor_id=user.id,
        )
    scan.commits_scanned = commits_scanned
    scan.branches_scanned = branches_scanned
    scan.files_scanned = files_scanned
    scan.finished_at = datetime.now(UTC)
    db.flush()
    append_evidence(
        db,
        kind="scan_completed",
        entity_type="scan",
        entity_id=scan.id,
        payload={
            "status": scan.status,
            "history_covered": scan.history_covered,
            "commits": commits_scanned,
            "branches": branches_scanned,
        },
        actor_id=user.id,
    )
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="scan_started",
        entity_type="scan",
        entity_id=scan.id,
        after={"status": scan.status, "history_covered": scan.history_covered},
    )
    db.commit()
    return {"id": scan.id, "status": scan.status, "history_covered": scan.history_covered}


@router.get("")
def list_scans(
    page: int = 1,
    page_size: int = 25,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = list(db.scalars(select(Scan).order_by(Scan.created_at.desc())))
    start = (page - 1) * page_size
    return {
        "items": [
            {
                "id": row.id,
                "repository_id": row.repository_id,
                "status": row.status,
                "history_covered": row.history_covered,
                "commits_scanned": row.commits_scanned,
                "branches_scanned": row.branches_scanned,
            }
            for row in rows[start : start + page_size]
        ],
        "page": page,
        "page_size": page_size,
        "total": len(rows),
    }


@router.get("/{scan_id}")
def get_scan(scan_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.get(Scan, scan_id)
    if row is None:
        raise NotFoundError()
    return {
        "id": row.id,
        "repository_id": row.repository_id,
        "status": row.status,
        "history_covered": row.history_covered,
        "commits_scanned": row.commits_scanned,
        "branches_scanned": row.branches_scanned,
        "progress": row.progress,
        "error": row.error,
    }


@router.post("/{scan_id}/cancel")
def cancel_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
):
    user, _ = auth
    row = db.get(Scan, scan_id)
    if row is None:
        raise NotFoundError()
    if row.status not in ("queued", "running"):
        return {"id": row.id, "status": row.status}
    row.status = "cancelled"
    row.history_covered = False
    row.finished_at = datetime.now(UTC)
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="scan_cancelled",
        entity_type="scan",
        entity_id=row.id,
        after={"status": "cancelled", "history_covered": False},
    )
    db.commit()
    return {"id": row.id, "status": "cancelled", "history_covered": False}
