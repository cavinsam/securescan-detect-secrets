"""Team and user administration APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_team_role
from app.core.database import get_db
from app.core.errors import NotFoundError, ValidationError
from app.core.security import hash_password
from app.evidence.chains import append_audit
from app.models.models import Role, Team, TeamMember, User

router = APIRouter(tags=["teams", "users"])


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    reveal_enabled: bool = True


@router.post("/teams")
def create_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, _ = auth
    if user.role.name != "platform_admin":
        from app.core.errors import NotAuthorizedError

        raise NotAuthorizedError()
    if db.scalar(select(Team).where(Team.name == payload.name)):
        raise ValidationError("A team with this name already exists.")
    team = Team(
        name=payload.name, description=payload.description, reveal_enabled=payload.reveal_enabled
    )
    db.add(team)
    db.flush()
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="team_created",
        entity_type="team",
        entity_id=team.id,
        after={"name": team.name, "reveal_enabled": team.reveal_enabled},
    )
    db.commit()
    return {"id": team.id, "name": team.name, "reveal_enabled": team.reveal_enabled}


@router.get("/teams")
def list_teams(
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin", "developer", "team_viewer")),
):
    user, memberships = auth
    if user.role.name == "platform_admin":
        rows = list(db.scalars(select(Team)))
    else:
        ids = [membership.team_id for membership in memberships]
        rows = list(db.scalars(select(Team).where(Team.id.in_(ids)))) if ids else []
    return {
        "items": [
            {"id": row.id, "name": row.name, "reveal_enabled": row.reveal_enabled} for row in rows
        ],
        "total": len(rows),
    }


class MemberUpdate(BaseModel):
    user_id: str
    team_role: str


@router.post("/teams/{team_id}/members")
def add_member(
    team_id: str,
    payload: MemberUpdate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, memberships = auth
    team = db.get(Team, team_id)
    if team is None or (
        user.role.name != "platform_admin"
        and not any(
            member.team_id == team_id and member.team_role == "team_admin" for member in memberships
        )
    ):
        raise NotFoundError()
    target = db.get(User, payload.user_id)
    if target is None:
        raise NotFoundError()
    if payload.team_role not in {"team_admin", "developer", "team_viewer"}:
        raise ValidationError("Invalid team role.")
    existing = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team_id, TeamMember.user_id == payload.user_id
        )
    )
    if existing:
        raise ValidationError("User is already a member of this team.")
    row = TeamMember(team_id=team_id, user_id=payload.user_id, team_role=payload.team_role)
    db.add(row)
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="team_member_added",
        entity_type="team",
        entity_id=team_id,
        after={"user_id": payload.user_id, "team_role": payload.team_role},
    )
    db.commit()
    return {"team_id": team_id, "user_id": payload.user_id, "team_role": payload.team_role}


@router.patch("/teams/{team_id}/members/{user_id}")
def update_member(
    team_id: str,
    user_id: str,
    payload: MemberUpdate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, _ = auth
    row = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )
    if row is None:
        raise NotFoundError()
    if payload.team_role not in {"team_admin", "developer", "team_viewer"}:
        raise ValidationError("Invalid team role.")
    before = row.team_role
    row.team_role = payload.team_role
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="team_member_role_changed",
        entity_type="team",
        entity_id=team_id,
        before={"user_id": user_id, "team_role": before},
        after={"user_id": user_id, "team_role": payload.team_role},
    )
    db.commit()
    return {"team_id": team_id, "user_id": user_id, "team_role": payload.team_role}


@router.delete("/teams/{team_id}/members/{user_id}")
def remove_member(
    team_id: str,
    user_id: str,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, _ = auth
    row = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )
    if row is None:
        raise NotFoundError()
    admins = list(
        db.scalars(
            select(TeamMember).where(
                TeamMember.team_id == team_id, TeamMember.team_role == "team_admin"
            )
        )
    )
    if row.team_role == "team_admin" and len(admins) <= 1:
        raise ValidationError("A team must keep at least one team administrator.")
    db.delete(row)
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="team_member_removed",
        entity_type="team",
        entity_id=team_id,
        before={"user_id": user_id},
    )
    db.commit()
    return {"deleted": True}


class UserCreate(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=12, max_length=256)
    global_role: str = "user"


@router.get("/users")
def list_users(db: Session = Depends(get_db), auth=Depends(require_team_role("team_admin"))):
    user, _ = auth
    if user.role.name != "platform_admin":
        raise NotFoundError()
    rows = list(db.scalars(select(User)))
    return {
        "items": [
            {
                "id": row.id,
                "email": row.email,
                "display_name": row.display_name,
                "role": row.role.name,
                "is_active": row.is_active,
            }
            for row in rows
        ],
        "total": len(rows),
    }


@router.post("/users")
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    auth=Depends(require_team_role("team_admin")),
):
    user, _ = auth
    if user.role.name != "platform_admin":
        raise NotFoundError()
    if payload.global_role not in {"platform_admin", "auditor", "user"}:
        raise ValidationError("Invalid global role.")
    if db.scalar(select(User).where(User.email == str(payload.email).lower())):
        raise ValidationError("A user with this email already exists.")
    role = db.scalar(select(Role).where(Role.name == payload.global_role))
    if role is None:
        role = Role(name=payload.global_role, permissions={})
        db.add(role)
        db.flush()
    row = User(
        email=str(payload.email).lower(),
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        role_id=role.id,
    )
    db.add(row)
    db.flush()
    append_audit(
        db,
        actor_id=user.id,
        actor_role=user.role.name,
        action="user_created",
        entity_type="user",
        entity_id=row.id,
        after={"email": row.email, "global_role": payload.global_role},
    )
    db.commit()
    return {"id": row.id, "email": row.email, "role": payload.global_role}
