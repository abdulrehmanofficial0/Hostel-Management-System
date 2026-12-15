from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.room_repository import get_room_type_by_id
from app.schemas.room import (
    AmenityCreate,
    AmenityOut,
    RatePlanCreate,
    RatePlanOut,
    RoomImageCreate,
    RoomImageOut,
    RoomTypeCreate,
    RoomTypeOut,
    RoomTypeUpdate,
)
from app.services import room_service


router = APIRouter()


@router.get("", response_model=List[RoomTypeOut])
def list_room_types(
    hotel_id: int = Query(default=1, ge=1),
    active_only: bool = True,
    db: Session = Depends(get_db),
) -> List[RoomTypeOut]:
    return [
        RoomTypeOut.model_validate(rt)
        for rt in room_service.list_room_types(db, hotel_id=hotel_id, active_only=active_only)
    ]


@router.get("/amenities", response_model=List[AmenityOut])
def list_amenities(db: Session = Depends(get_db)) -> List[AmenityOut]:
    return [AmenityOut.model_validate(a) for a in room_service.list_amenities(db)]


@router.post("/amenities", response_model=AmenityOut, status_code=201)
def create_amenity(
    payload: AmenityCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("room.manage")),
) -> AmenityOut:
    return AmenityOut.model_validate(room_service.create_amenity(db, payload))


@router.get("/rate-plans", response_model=List[RatePlanOut])
def list_rate_plans(
    hotel_id: int = 1,
    room_type_id: Optional[int] = None,
    db: Session = Depends(get_db),
) -> List[RatePlanOut]:
    return [
        RatePlanOut.model_validate(rp)
        for rp in room_service.list_rate_plans(db, hotel_id=hotel_id, room_type_id=room_type_id)
    ]


@router.post("/rate-plans", response_model=RatePlanOut, status_code=201)
def create_rate_plan(
    payload: RatePlanCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("room.manage")),
) -> RatePlanOut:
    return RatePlanOut.model_validate(room_service.create_rate_plan(db, payload))


@router.get("/{room_type_id}", response_model=RoomTypeOut)
def get_room_type(room_type_id: int, db: Session = Depends(get_db)) -> RoomTypeOut:
    rt = get_room_type_by_id(db, room_type_id)
    if not rt:
        raise NotFoundError("Room type not found")
    return RoomTypeOut.model_validate(rt)


@router.post("", response_model=RoomTypeOut, status_code=201)
def create_room_type(
    payload: RoomTypeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("room.manage")),
) -> RoomTypeOut:
    return RoomTypeOut.model_validate(room_service.create_room_type(db, payload))


@router.patch("/{room_type_id}", response_model=RoomTypeOut)
def update_room_type(
    room_type_id: int,
    payload: RoomTypeUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("room.manage")),
) -> RoomTypeOut:
    return RoomTypeOut.model_validate(
        room_service.update_room_type(db, room_type_id, payload)
    )


@router.post("/{room_type_id}/images", response_model=RoomImageOut, status_code=201)
def add_room_image(
    room_type_id: int,
    payload: RoomImageCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("room.manage")),
) -> RoomImageOut:
    return RoomImageOut.model_validate(
        room_service.add_room_type_image(db, room_type_id, payload)
    )
