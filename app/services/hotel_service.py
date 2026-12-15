from datetime import time
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.models.booking import CancellationPolicy
from app.models.hotel import Hotel
from app.schemas.hotel import CancellationPolicyCreate, HotelSettingsUpdate
from app.services.audit_service import record_audit_log


def get_or_create_default_hotel(db: Session, hotel_id: int = settings.DEFAULT_HOTEL_ID) -> Hotel:
    hotel = db.scalar(select(Hotel).where(Hotel.id == hotel_id))
    if not hotel:
        hotel = Hotel(
            id=hotel_id,
            name="HotelX Pro Grand Hotel",
            email="reservations@hotelxpro.local",
            phone="+1-555-0100",
            address="100 Hospitality Boulevard, City Center",
            timezone="UTC",
            currency_code="USD",
            check_in_time=time(14, 0),
            check_out_time=time(12, 0),
            tax_rate=Decimal("10.00"),
            service_charge_rate=Decimal("5.00"),
            settings={
                "allow_online_booking": True,
                "enable_room_service": True,
                "require_cleaning_inspection": True,
                "auto_confirm_online_bookings": True,
            },
        )
        db.add(hotel)
        try:
            db.commit()
            db.refresh(hotel)
        except IntegrityError:
            db.rollback()
            hotel = db.scalar(select(Hotel).where(Hotel.id == hotel_id))
            if not hotel:
                raise
    return hotel


def get_hotel_by_id(db: Session, hotel_id: int) -> Hotel:
    hotel = db.scalar(select(Hotel).where(Hotel.id == hotel_id))
    if not hotel:
        raise NotFoundError("Hotel not found")
    return hotel


def update_hotel_settings(
    db: Session,
    hotel_id: int,
    payload: HotelSettingsUpdate,
    actor_id: Optional[int] = None,
) -> Hotel:
    hotel = get_hotel_by_id(db, hotel_id)
    before = {
        "name": hotel.name,
        "currency_code": hotel.currency_code,
        "tax_rate": str(hotel.tax_rate),
        "service_charge_rate": str(hotel.service_charge_rate),
    }
    updates = payload.model_dump(exclude_unset=True)
    if "currency_code" in updates and updates["currency_code"]:
        updates["currency_code"] = updates["currency_code"].upper()
    if "settings" in updates and updates["settings"] is not None:
        merged = dict(hotel.settings or {})
        merged.update(updates["settings"])
        updates["settings"] = merged

    for field, value in updates.items():
        setattr(hotel, field, value)

    record_audit_log(
        db,
        user_id=actor_id,
        action="hotel.settings_updated",
        entity_type="hotel",
        entity_id=hotel.id,
        before_data=before,
        after_data={
            "name": hotel.name,
            "currency_code": hotel.currency_code,
            "tax_rate": str(hotel.tax_rate),
            "service_charge_rate": str(hotel.service_charge_rate),
        },
    )
    db.commit()
    db.refresh(hotel)
    return hotel


def list_cancellation_policies(db: Session, hotel_id: int) -> list[CancellationPolicy]:
    return list(
        db.scalars(
            select(CancellationPolicy).where(CancellationPolicy.hotel_id == hotel_id)
        ).all()
    )


def create_cancellation_policy(
    db: Session,
    hotel_id: int,
    payload: CancellationPolicyCreate,
) -> CancellationPolicy:
    get_hotel_by_id(db, hotel_id)
    policy = CancellationPolicy(
        hotel_id=hotel_id,
        name=payload.name.strip(),
        policy_rules=payload.policy_rules,
        is_active=payload.is_active,
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)
    return policy
