"""Repository API."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_team_role
from app.core.database import get_db
from app.core.errors import NotFoundError
from app.evidence.chains import append_audit, append_evidence
from app.models.models import Repository, TeamMember, User

router = APIRouter(prefix="/repositories", tags=["repositories"])


class RepositoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    team_id: str
    source_type: str
    location: str = Field(min_length=1)
    authorized_for_testing: bool = False
    provenance: dict = Field(default_factory=dict)


@router.post("")
def create_repository(
    payload: RepositoryCreate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer")),
) -> dict:
    user, memberships = auth
    if (
        not any(member.team_id == payload.team_id for member in memberships)
        and user.role.name != "platform_admin"
    ):
        raise NotFoundError("Team not found.")
    row = Repository(
        name=payload.name,
        team_id=payload.team_id,
        source_type=payload.source_type,
        location=payload.location,
        authorized_for_testing=payload.authorized_for_testing,
        provenance=payload.provenance,
    )
    db.add(row)
    db.flush()
    append_evidence(
        db,
        kind="config_change",
        entity_type="repository",
        entity_id=row.id,
        payload={"authorized_for_testing": row.authorized_for_testing},
        actor_id=user.id,
    )
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="repository_registered",
        entity_type="repository",
        entity_id=row.id,
        after={"name": row.name, "authorized": row.authorized_for_testing},
    )
    db.commit()
    return {"id": row.id, "name": row.name, "authorized_for_testing": row.authorized_for_testing}


@router.get("")
def list_repositories(
    page: int = 1,
    page_size: int = 25,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    memberships = list(db.scalars(select(TeamMember).where(TeamMember.user_id == user.id)))
    team_ids = [member.team_id for member in memberships]
    query = select(Repository).where(
        Repository.team_id.in_(team_ids), Repository.archived_at.is_(None)
    )
    rows = list(db.scalars(query))
    if user.role.name == "platform_admin":
        rows = list(db.scalars(select(Repository).where(Repository.archived_at.is_(None))))
    start = (page - 1) * page_size
    return {
        "items": [
            {
                "id": row.id,
                "name": row.name,
                "team_id": row.team_id,
                "authorized_for_testing": row.authorized_for_testing,
                "commit_count": row.commit_count,
                "branch_count": row.branch_count,
            }
            for row in rows[start : start + page_size]
        ],
        "page": page,
        "page_size": page_size,
        "total": len(rows),
    }


@router.get("/{repository_id}")
def get_repository(
    repository_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    row = db.get(Repository, repository_id)
    if row is None:
        raise NotFoundError()
    membership = db.scalar(
        select(TeamMember).where(TeamMember.team_id == row.team_id, TeamMember.user_id == user.id)
    )
    if membership is None and user.role.name not in ("auditor", "platform_admin"):
        raise NotFoundError()
    return {
        "id": row.id,
        "name": row.name,
        "team_id": row.team_id,
        "source_type": row.source_type,
        "authorized_for_testing": row.authorized_for_testing,
        "head_sha": row.head_sha,
        "commit_count": row.commit_count,
        "branch_count": row.branch_count,
        "provenance": row.provenance,
    }
