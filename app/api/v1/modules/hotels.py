from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.hotel import (
    CancellationPolicyCreate,
    CancellationPolicyOut,
    HotelOut,
    HotelSettingsUpdate,
)
from app.services import hotel_service


router = APIRouter()


@router.get("/current", response_model=HotelOut)
def get_public_hotel_profile(db: Session = Depends(get_db)) -> HotelOut:
    return HotelOut.model_validate(hotel_service.get_or_create_default_hotel(db))


@router.patch("/current", response_model=HotelOut)
def update_hotel_profile(
    payload: HotelSettingsUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("hotel.settings.update")),
) -> HotelOut:
    return HotelOut.model_validate(
        hotel_service.update_hotel_settings(db, 1, payload, actor_id=actor.id)
    )


@router.get("/current/cancellation-policies", response_model=List[CancellationPolicyOut])
def get_cancellation_policies(db: Session = Depends(get_db)) -> List[CancellationPolicyOut]:
    return [
        CancellationPolicyOut.model_validate(p)
        for p in hotel_service.list_cancellation_policies(db, 1)
    ]


@router.post("/current/cancellation-policies", response_model=CancellationPolicyOut, status_code=201)
def create_cancellation_policy(
    payload: CancellationPolicyCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("hotel.settings.update")),
) -> CancellationPolicyOut:
    return CancellationPolicyOut.model_validate(
        hotel_service.create_cancellation_policy(db, 1, payload)
    )
