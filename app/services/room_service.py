from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.amenity import Amenity
from app.models.room import Room
from app.models.room_type import RatePlan, RoomImage, RoomType
from app.repositories.room_repository import get_room_by_id, get_room_type_by_id
from app.schemas.room import (
    AmenityCreate,
    RatePlanCreate,
    RoomCreate,
    RoomImageCreate,
    RoomTypeCreate,
    RoomTypeUpdate,
    RoomUpdate,
)
from app.services.audit_service import record_audit_log
from app.utils.money import to_decimal


def list_amenities(db: Session) -> list[Amenity]:
    return list(db.scalars(select(Amenity).order_by(Amenity.name)).all())


def create_amenity(db: Session, payload: AmenityCreate) -> Amenity:
    name = payload.name.strip()
    if db.scalar(select(Amenity).where(Amenity.name == name)):
        raise ConflictError("Amenity already exists")
    amenity = Amenity(name=name, description=payload.description)
    db.add(amenity)
    db.commit()
    db.refresh(amenity)
    return amenity


def list_room_types(
    db: Session, hotel_id: int = 1, active_only: bool = False
) -> list[RoomType]:
    stmt = (
        select(RoomType)
        .options(selectinload(RoomType.amenities), selectinload(RoomType.images))
        .where(RoomType.hotel_id == hotel_id)
    )
    if active_only:
        stmt = stmt.where(RoomType.is_active.is_(True))
    return list(db.scalars(stmt.order_by(RoomType.id)).all())


def create_room_type(db: Session, payload: RoomTypeCreate) -> RoomType:
    amenities = (
        list(db.scalars(select(Amenity).where(Amenity.id.in_(payload.amenity_ids))).all())
        if payload.amenity_ids
        else []
    )
    rt = RoomType(
        hotel_id=payload.hotel_id,
        name=payload.name.strip(),
        description=payload.description,
        max_adults=payload.max_adults,
        max_children=payload.max_children,
        base_price=to_decimal(payload.base_price),
        is_active=payload.is_active,
    )
    rt.amenities = amenities
    db.add(rt)
    db.commit()
    return get_room_type_by_id(db, rt.id) or rt


def update_room_type(db: Session, room_type_id: int, payload: RoomTypeUpdate) -> RoomType:
    rt = get_room_type_by_id(db, room_type_id)
    if not rt:
        raise NotFoundError("Room type not found")

    updates = payload.model_dump(exclude_unset=True)
    amenity_ids = updates.pop("amenity_ids", None)
    if "base_price" in updates and updates["base_price"] is not None:
        updates["base_price"] = to_decimal(updates["base_price"])
    for field, value in updates.items():
        setattr(rt, field, value)
    if amenity_ids is not None:
        rt.amenities = list(
            db.scalars(select(Amenity).where(Amenity.id.in_(amenity_ids))).all()
        )
    db.commit()
    return get_room_type_by_id(db, rt.id) or rt


def add_room_type_image(db: Session, room_type_id: int, payload: RoomImageCreate) -> RoomImage:
    rt = get_room_type_by_id(db, room_type_id)
    if not rt:
        raise NotFoundError("Room type not found")
    img = RoomImage(
        room_type_id=room_type_id,
        image_url=payload.image_url.strip(),
        alt_text=payload.alt_text,
        sort_order=payload.sort_order,
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    return img


def list_rate_plans(db: Session, hotel_id: int = 1, room_type_id: Optional[int] = None) -> list[RatePlan]:
    stmt = select(RatePlan).where(RatePlan.hotel_id == hotel_id)
    if room_type_id is not None:
        stmt = stmt.where(RatePlan.room_type_id == room_type_id)
    return list(db.scalars(stmt.order_by(RatePlan.id)).all())


def create_rate_plan(db: Session, payload: RatePlanCreate) -> RatePlan:
    rt = get_room_type_by_id(db, payload.room_type_id)
    if not rt or rt.hotel_id != payload.hotel_id:
        raise ValidationDomainError("Room type does not belong to the specified hotel")
    if payload.valid_from and payload.valid_to and payload.valid_to < payload.valid_from:
        raise ValidationDomainError("Rate plan valid_to must be on or after valid_from")
    plan = RatePlan(
        hotel_id=payload.hotel_id,
        room_type_id=payload.room_type_id,
        name=payload.name.strip(),
        nightly_price=to_decimal(payload.nightly_price),
        valid_from=payload.valid_from,
        valid_to=payload.valid_to,
        conditions=payload.conditions,
        is_active=payload.is_active,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def list_rooms(
    db: Session,
    hotel_id: int = 1,
    status_filter: Optional[str] = None,
    room_type_id: Optional[int] = None,
    floor_number: Optional[int] = None,
) -> list[Room]:
    stmt = (
        select(Room)
        .options(selectinload(Room.room_type).selectinload(RoomType.amenities))
        .where(Room.hotel_id == hotel_id)
    )
    if status_filter:
        stmt = stmt.where(Room.operational_status == status_filter)
    if room_type_id is not None:
        stmt = stmt.where(Room.room_type_id == room_type_id)
    if floor_number is not None:
        stmt = stmt.where(Room.floor_number == floor_number)
    return list(db.scalars(stmt.order_by(Room.floor_number, Room.room_number)).all())


def get_room_or_404(db: Session, room_id: int) -> Room:
    room = get_room_by_id(db, room_id)
    if not room:
        raise NotFoundError("Room not found")
    return room


def create_room(db: Session, payload: RoomCreate, actor_id: Optional[int] = None) -> Room:
    rt = get_room_type_by_id(db, payload.room_type_id)
    if not rt or rt.hotel_id != payload.hotel_id:
        raise ValidationDomainError("Room type does not belong to the specified hotel")
    existing = db.scalar(
        select(Room).where(
            Room.hotel_id == payload.hotel_id,
            Room.room_number == payload.room_number.strip(),
        )
    )
    if existing:
        raise ConflictError("Room number already exists in this hotel")

    room = Room(
        hotel_id=payload.hotel_id,
        room_type_id=payload.room_type_id,
        room_number=payload.room_number.strip(),
        floor_number=payload.floor_number,
        operational_status=payload.operational_status.value,
        capacity_override=payload.capacity_override,
        notes=payload.notes,
    )
    db.add(room)
    db.flush()
    record_audit_log(
        db,
        user_id=actor_id,
        action="room.created",
        entity_type="room",
        entity_id=room.id,
        after_data={"room_number": room.room_number, "status": room.operational_status},
    )
    db.commit()
    return get_room_by_id(db, room.id) or room


def update_room(
    db: Session,
    room_id: int,
    payload: RoomUpdate,
    actor_id: Optional[int] = None,
) -> Room:
    room = get_room_or_404(db, room_id)
    before = {
        "room_type_id": room.room_type_id,
        "room_number": room.room_number,
        "operational_status": room.operational_status,
    }
    updates = payload.model_dump(exclude_unset=True)
    if "room_type_id" in updates and updates["room_type_id"] is not None:
        rt = get_room_type_by_id(db, updates["room_type_id"])
        if not rt or rt.hotel_id != room.hotel_id:
            raise ValidationDomainError("Room type does not belong to the room's hotel")
    if "operational_status" in updates and updates["operational_status"] is not None:
        updates["operational_status"] = updates["operational_status"].value

    for field, value in updates.items():
        setattr(room, field, value)

    record_audit_log(
        db,
        user_id=actor_id,
        action="room.updated",
        entity_type="room",
        entity_id=room.id,
        before_data=before,
        after_data={
            "room_type_id": room.room_type_id,
            "room_number": room.room_number,
            "operational_status": room.operational_status,
        },
    )
    db.commit()
    return get_room_by_id(db, room.id) or room


def update_room_operational_status(
    db: Session,
    room_id: int,
    new_status: str,
    notes: Optional[str] = None,
    actor_id: Optional[int] = None,
) -> Room:
    room = get_room_or_404(db, room_id)
    old_status = room.operational_status
    room.operational_status = new_status
    if notes is not None:
        room.notes = notes
    record_audit_log(
        db,
        user_id=actor_id,
        action="room.status_updated",
        entity_type="room",
        entity_id=room.id,
        before_data={"operational_status": old_status},
        after_data={"operational_status": new_status},
    )
    db.commit()
    return get_room_by_id(db, room.id) or room
