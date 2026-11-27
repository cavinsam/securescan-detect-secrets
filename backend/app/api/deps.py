"""FastAPI authentication and authorization dependencies."""

from __future__ import annotations

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import UnauthenticatedError
from app.core.security import decode_access_token
from app.models.models import TeamMember, User


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthenticatedError("Authentication is required.")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise UnauthenticatedError("Authentication is required.") from exc
    subject = str(payload.get("sub", ""))
    user = db.scalar(select(User).where(User.id == subject))
    if user is None or not user.is_active:
        raise UnauthenticatedError("Authentication is required.")
    return user


def require_team_role(*roles: str):
    def dependency(
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user),
    ) -> tuple[User, list[TeamMember]]:
        memberships = list(db.scalars(select(TeamMember).where(TeamMember.user_id == user.id)))
        if user.role.name == "platform_admin":
            return user, memberships
        if not any(member.team_role in roles for member in memberships):
            from app.core.errors import NotAuthorizedError

            raise NotAuthorizedError()
        return user, memberships

    return dependency
