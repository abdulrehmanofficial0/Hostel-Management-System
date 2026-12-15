from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_permissions
from app.models.user import User
from app.schemas.review import ComplaintCreate, ComplaintOut, ComplaintUpdateRequest
from app.services import guest_service, review_service


router = APIRouter()


@router.get("", response_model=List[ComplaintOut])
def list_complaints(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> List[ComplaintOut]:
    if "complaint.manage" in actor.permission_codes or "super_admin" in actor.role_names:
        rows = review_service.list_complaints(db)
    else:
        guest = guest_service.get_or_create_guest_for_user(db, actor)
        db.commit()
        rows = review_service.list_complaints(db, guest_id=guest.id)
    return [ComplaintOut.model_validate(c) for c in rows]


@router.post("", response_model=ComplaintOut, status_code=201)
def submit_complaint(
    payload: ComplaintCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> ComplaintOut:
    return ComplaintOut.model_validate(review_service.submit_complaint(db, payload, actor))


@router.patch("/{complaint_id}", response_model=ComplaintOut)
def update_complaint(
    complaint_id: int,
    payload: ComplaintUpdateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("complaint.manage")),
) -> ComplaintOut:
    return ComplaintOut.model_validate(
        review_service.update_complaint(db, complaint_id, payload)
    )
