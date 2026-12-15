from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.guest import Guest


def get_guest_by_id(db: Session, guest_id: int) -> Optional[Guest]:
    return db.scalar(select(Guest).where(Guest.id == guest_id))


def get_guest_by_user_id(db: Session, user_id: int) -> Optional[Guest]:
    return db.scalar(select(Guest).where(Guest.user_id == user_id))


def search_guests(db: Session, query: str, limit: int = 25) -> list[Guest]:
    pattern = f"%{query.strip()}%"
    stmt = (
        select(Guest)
        .where(
            or_(
                Guest.first_name.ilike(pattern),
                Guest.last_name.ilike(pattern),
                Guest.email.ilike(pattern),
                Guest.phone.ilike(pattern),
            )
        )
        .order_by(Guest.id.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())
