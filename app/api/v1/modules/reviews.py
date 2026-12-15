from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_permissions
from app.core.constants import ModerationStatus
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewModerateRequest, ReviewOut
from app.services import review_service


router = APIRouter()


@router.get("/public", response_model=List[ReviewOut])
def list_approved_reviews(db: Session = Depends(get_db)) -> List[ReviewOut]:
    return [
        ReviewOut.model_validate(r)
        for r in review_service.list_reviews(db, status_filter=ModerationStatus.APPROVED.value)
    ]


@router.get("", response_model=List[ReviewOut])
def list_all_reviews(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("review.moderate")),
) -> List[ReviewOut]:
    return [
        ReviewOut.model_validate(r)
        for r in review_service.list_reviews(db, status_filter=status_filter)
    ]


@router.post("", response_model=ReviewOut, status_code=201)
def submit_review(
    payload: ReviewCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> ReviewOut:
    return ReviewOut.model_validate(review_service.submit_review(db, payload, actor))


@router.patch("/{review_id}/moderate", response_model=ReviewOut)
def moderate_review(
    review_id: int,
    payload: ReviewModerateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("review.moderate")),
) -> ReviewOut:
    return ReviewOut.model_validate(
        review_service.moderate_review(db, review_id, payload)
    )
