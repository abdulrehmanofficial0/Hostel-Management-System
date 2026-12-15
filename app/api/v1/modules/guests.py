from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.guest import GuestDocument
from app.models.user import User
from app.schemas.guest import (
    GuestCreate,
    GuestDocumentCreate,
    GuestDocumentMaskedOut,
    GuestStaffOut,
    GuestUpdate,
)
from app.services import guest_service


router = APIRouter()


@router.get("", response_model=List[GuestStaffOut])
def search_guests(
    q: str = Query(default="", max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("guest.view")),
) -> List[GuestStaffOut]:
    return [GuestStaffOut.model_validate(g) for g in guest_service.find_guests(db, q)]


@router.post("", response_model=GuestStaffOut, status_code=201)
def create_guest(
    payload: GuestCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("guest.manage")),
) -> GuestStaffOut:
    return GuestStaffOut.model_validate(
        guest_service.create_guest_profile(db, payload, actor_id=actor.id)
    )


@router.get("/{guest_id}", response_model=GuestStaffOut)
def get_guest(
    guest_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("guest.view")),
) -> GuestStaffOut:
    return GuestStaffOut.model_validate(guest_service.get_guest_or_404(db, guest_id))


@router.patch("/{guest_id}", response_model=GuestStaffOut)
def update_guest(
    guest_id: int,
    payload: GuestUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("guest.manage")),
) -> GuestStaffOut:
    return GuestStaffOut.model_validate(
        guest_service.update_guest_profile(
            db, guest_id, payload, actor=actor, allow_staff_notes=True
        )
    )


@router.post("/{guest_id}/documents", response_model=GuestDocumentMaskedOut, status_code=201)
def verify_guest_document(
    guest_id: int,
    payload: GuestDocumentCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("guest.document.view")),
) -> GuestDocumentMaskedOut:
    return guest_service.add_guest_document(db, guest_id, payload, actor.id)


@router.get("/{guest_id}/documents", response_model=List[GuestDocumentMaskedOut])
def list_guest_documents(
    guest_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("guest.document.view")),
) -> List[GuestDocumentMaskedOut]:
    guest_service.get_guest_or_404(db, guest_id)
    docs = list(
        db.scalars(select(GuestDocument).where(GuestDocument.guest_id == guest_id)).all()
    )
    return [guest_service.to_masked_document(d) for d in docs]
