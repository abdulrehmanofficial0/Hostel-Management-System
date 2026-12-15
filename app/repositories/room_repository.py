from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.models.room import Room
from app.models.room_type import RoomType


def get_room_by_id(db: Session, room_id: int) -> Optional[Room]:
    stmt = (
        select(Room)
        .options(selectinload(Room.room_type).selectinload(RoomType.amenities))
        .where(Room.id == room_id)
    )
    return db.scalar(stmt)


def lock_rooms_for_update(db: Session, room_ids: list[int]) -> list[Room]:
    """Lock target room rows in deterministic ID order to prevent concurrent double-booking."""
    if not room_ids:
        return []
    ordered_ids = sorted(set(room_ids))
    if db.bind is not None and db.bind.dialect.name == "sqlite":
        # SQLite ignores FOR UPDATE; a no-op UPDATE acquires a write lock before overlap checks.
        db.execute(update(Room).where(Room.id.in_(ordered_ids)).values(id=Room.id))
    stmt = (
        select(Room)
        .where(Room.id.in_(ordered_ids))
        .order_by(Room.id)
        .with_for_update()
    )
    return list(db.scalars(stmt).all())


def get_room_type_by_id(db: Session, room_type_id: int) -> Optional[RoomType]:
    stmt = (
        select(RoomType)
        .options(selectinload(RoomType.amenities), selectinload(RoomType.images))
        .where(RoomType.id == room_type_id)
    )
    return db.scalar(stmt)
