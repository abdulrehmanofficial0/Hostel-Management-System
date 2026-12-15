from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.role import Role
from app.models.user import User


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    stmt = (
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == user_id)
    )
    return db.scalar(stmt)


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    stmt = (
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.email == email.strip().lower())
    )
    return db.scalar(stmt)


def list_users(db: Session, skip: int = 0, limit: int = 50, search: str | None = None) -> list[User]:
    stmt = select(User).options(selectinload(User.roles))
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where((User.full_name.ilike(pattern)) | (User.email.ilike(pattern)))
    stmt = stmt.order_by(User.id.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())
