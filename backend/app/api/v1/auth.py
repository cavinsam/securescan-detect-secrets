"""Authentication endpoints."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.errors import UnauthenticatedError
from app.core.security import create_access_token, verify_password
from app.models.models import TeamMember, User
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or (user.locked_until and user.locked_until > datetime.now(UTC)):
        raise UnauthenticatedError("The email or password is incorrect.")
    if not verify_password(payload.password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= 5:
            user.locked_until = datetime.now(UTC).replace(second=0, microsecond=0)
        db.commit()
        raise UnauthenticatedError("The email or password is incorrect.")
    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = datetime.now(UTC)
    db.commit()
    team_ids = [
        member.team_id
        for member in db.scalars(select(TeamMember).where(TeamMember.user_id == user.id))
    ]
    return TokenResponse(access_token=create_access_token(user.id, team_ids))


@router.post("/logout")
def logout(_: User = Depends(get_current_user)) -> dict[str, bool]:
    return {"logged_out": True}


@router.post("/refresh", response_model=TokenResponse)
def refresh(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TokenResponse:
    team_ids = [
        member.team_id
        for member in db.scalars(select(TeamMember).where(TeamMember.user_id == user.id))
    ]
    return TokenResponse(access_token=create_access_token(user.id, team_ids))


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> dict[str, str]:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role.name,
    }
