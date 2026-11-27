"""Seed roles, teams and the initial operator user."""

from __future__ import annotations

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.models import Role, Team, TeamMember, User


def seed() -> dict[str, str]:
    db = SessionLocal()
    try:
        for name in ("platform_admin", "auditor", "user"):
            if db.scalar(select(Role).where(Role.name == name)) is None:
                db.add(Role(name=name, permissions={}))
        db.flush()
        team = db.scalar(select(Team).where(Team.name == "Commerce Platform"))
        if team is None:
            team = Team(
                name="Commerce Platform",
                description="Synthetic presentation team",
                reveal_enabled=True,
            )
            db.add(team)
            db.flush()
        settings = get_settings()
        admin = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
        if admin is None:
            role = db.scalar(select(Role).where(Role.name == "platform_admin"))
            if role is None:
                raise RuntimeError("role seed failed")
            admin = User(
                email=settings.admin_email.lower(),
                display_name="SecureScan Administrator",
                password_hash=hash_password(settings.admin_initial_password),
                role_id=role.id,
            )
            db.add(admin)
            db.flush()
        if (
            db.scalar(
                select(TeamMember).where(
                    TeamMember.team_id == team.id, TeamMember.user_id == admin.id
                )
            )
            is None
        ):
            db.add(TeamMember(team_id=team.id, user_id=admin.id, team_role="team_admin"))
        db.commit()
        return {"team_id": team.id, "admin_id": admin.id}
    finally:
        db.close()
