from datetime import date
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.room import (
    AvailableRoomOut,
    RoomCreate,
    RoomOut,
    RoomStatusUpdate,
    RoomUpdate,
)
from app.services import availability_service, room_service


router = APIRouter()


@router.get("/availability", response_model=List[AvailableRoomOut])
def search_availability(
    check_in_date: date = Query(...),
    check_out_date: date = Query(...),
    adults: int = Query(default=1, ge=1, le=20),
    children: int = Query(default=0, ge=0, le=20),
    room_type_id: Optional[int] = None,
    max_price: Optional[Decimal] = None,
    hotel_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
) -> List[AvailableRoomOut]:
    return availability_service.search_available_rooms(
        db,
        hotel_id=hotel_id,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        adults=adults,
        children=children,
        room_type_id=room_type_id,
        max_price=max_price,
    )


@router.get("", response_model=List[RoomOut])
def list_rooms(
    hotel_id: int = Query(default=1, ge=1),
    status: Optional[str] = None,
    room_type_id: Optional[int] = None,
    floor_number: Optional[int] = None,
    db: Session = Depends(get_db),
) -> List[RoomOut]:
    rooms = room_service.list_rooms(
        db,
        hotel_id=hotel_id,
        status_filter=status,
        room_type_id=room_type_id,
        floor_number=floor_number,
    )
    return [RoomOut.model_validate(r) for r in rooms]


@router.get("/{room_id}", response_model=RoomOut)
def get_room_details(room_id: int, db: Session = Depends(get_db)) -> RoomOut:
    return RoomOut.model_validate(room_service.get_room_or_404(db, room_id))


@router.post("", response_model=RoomOut, status_code=201)
def create_room(
    payload: RoomCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("room.manage")),
) -> RoomOut:
    return RoomOut.model_validate(room_service.create_room(db, payload, actor_id=actor.id))


@router.patch("/{room_id}", response_model=RoomOut)
def update_room(
    room_id: int,
    payload: RoomUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("room.manage")),
) -> RoomOut:
    return RoomOut.model_validate(
        room_service.update_room(db, room_id, payload, actor_id=actor.id)
    )


@router.patch("/{room_id}/status", response_model=RoomOut)
def update_room_status(
    room_id: int,
    payload: RoomStatusUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("room.status.update")),
) -> RoomOut:
    return RoomOut.model_validate(
        room_service.update_room_operational_status(
            db,
            room_id,
            payload.operational_status.value,
            notes=payload.notes,
            actor_id=actor.id,
        )
    )
