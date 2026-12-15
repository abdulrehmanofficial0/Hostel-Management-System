from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationDomainError
from app.core.security import decrypt_sensitive_value, encrypt_sensitive_value
from app.models.guest import Guest, GuestDocument
from app.models.user import User
from app.repositories.guest_repository import (
    get_guest_by_id,
    get_guest_by_user_id,
    search_guests,
)
from app.schemas.guest import (
    GuestCreate,
    GuestDocumentCreate,
    GuestDocumentMaskedOut,
    GuestUpdate,
)
from app.services.audit_service import record_audit_log
from app.utils.date_time import utc_now_naive
from app.utils.validators import mask_sensitive_reference, validate_phone


def get_or_create_guest_for_user(db: Session, user: User) -> Guest:
    guest = get_guest_by_user_id(db, user.id)
    if guest:
        return guest
    parts = [p for p in user.full_name.strip().split() if p]
    guest = Guest(
        user_id=user.id,
        first_name=parts[0] if parts else "Guest",
        last_name=" ".join(parts[1:]) if len(parts) > 1 else "-",
        email=user.email,
        phone=user.phone or "N/A",
    )
    db.add(guest)
    db.flush()
    return guest


def get_guest_or_404(db: Session, guest_id: int) -> Guest:
    guest = get_guest_by_id(db, guest_id)
    if not guest:
        raise NotFoundError("Guest profile not found")
    return guest


def create_guest_profile(
    db: Session,
    payload: GuestCreate,
    actor_id: Optional[int] = None,
) -> Guest:
    phone_clean = validate_phone(payload.phone)
    if not phone_clean:
        raise ValidationDomainError("Guest phone number is required")
    guest = Guest(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=payload.email.strip().lower() if payload.email else None,
        phone=phone_clean,
        address=payload.address,
        emergency_contact=payload.emergency_contact,
        notes=payload.notes,
        preferences=payload.preferences,
    )
    db.add(guest)
    db.flush()
    record_audit_log(
        db,
        user_id=actor_id,
        action="guest.created",
        entity_type="guest",
        entity_id=guest.id,
        after_data={"full_name": guest.full_name, "phone": guest.phone},
    )
    db.commit()
    db.refresh(guest)
    return guest


def update_guest_profile(
    db: Session,
    guest_id: int,
    payload: GuestUpdate,
    actor: User,
    allow_staff_notes: bool = False,
) -> Guest:
    guest = get_guest_or_404(db, guest_id)
    if not allow_staff_notes and guest.user_id != actor.id:
        raise ForbiddenError("Cannot modify another guest's profile")

    updates = payload.model_dump(exclude_unset=True)
    if not allow_staff_notes:
        updates.pop("notes", None)
    if "phone" in updates and updates["phone"] is not None:
        updates["phone"] = validate_phone(updates["phone"])
    if "email" in updates and updates["email"] is not None:
        updates["email"] = updates["email"].strip().lower()

    for field, value in updates.items():
        setattr(guest, field, value)

    db.commit()
    db.refresh(guest)
    return guest


def find_guests(db: Session, query: str) -> list[Guest]:
    if not query.strip():
        return list(db.scalars(select(Guest).order_by(Guest.id.desc()).limit(25)).all())
    return search_guests(db, query)


def add_guest_document(
    db: Session,
    guest_id: int,
    payload: GuestDocumentCreate,
    verified_by_user_id: int,
) -> GuestDocumentMaskedOut:
    guest = get_guest_or_404(db, guest_id)
    encrypted = encrypt_sensitive_value(payload.document_number.strip())
    doc = GuestDocument(
        guest_id=guest.id,
        document_type=payload.document_type.strip(),
        document_reference_encrypted=encrypted,
        storage_key=payload.storage_key,
        verified_by=verified_by_user_id,
        verified_at=utc_now_naive(),
    )
    db.add(doc)
    db.flush()
    record_audit_log(
        db,
        user_id=verified_by_user_id,
        action="guest.document_verified",
        entity_type="guest_document",
        entity_id=doc.id,
        after_data={"guest_id": guest.id, "document_type": doc.document_type},
    )
    db.commit()
    db.refresh(doc)
    return to_masked_document(doc)


def to_masked_document(doc: GuestDocument) -> GuestDocumentMaskedOut:
    try:
        raw = decrypt_sensitive_value(doc.document_reference_encrypted)
        masked = mask_sensitive_reference(raw)
    except ValueError:
        masked = "****"
    return GuestDocumentMaskedOut(
        id=doc.id,
        guest_id=doc.guest_id,
        document_type=doc.document_type,
        masked_reference=masked,
        verified_by=doc.verified_by,
        verified_at=doc.verified_at,
    )
