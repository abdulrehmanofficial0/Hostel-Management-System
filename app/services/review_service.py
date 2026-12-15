from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import BookingStatus, ComplaintStatus, ModerationStatus
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.booking import Booking
from app.models.complaint import Complaint
from app.models.review import Review
from app.models.user import User
from app.schemas.review import (
    ComplaintCreate,
    ComplaintUpdateRequest,
    ReviewCreate,
    ReviewModerateRequest,
)
from app.services.guest_service import get_or_create_guest_for_user


def submit_review(db: Session, payload: ReviewCreate, actor: User) -> Review:
    guest = get_or_create_guest_for_user(db, actor)
    booking = db.scalar(select(Booking).where(Booking.id == payload.booking_id))
    if not booking:
        raise NotFoundError("Booking not found")
    if booking.guest_id != guest.id:
        raise ForbiddenError("You can only review your own completed bookings")
    if booking.booking_status != BookingStatus.CHECKED_OUT.value:
        raise ConflictError("Reviews are only eligible after checkout is completed")
    if db.scalar(select(Review).where(Review.booking_id == booking.id)):
        raise ConflictError("A review has already been submitted for this stay")

    review = Review(
        booking_id=booking.id,
        guest_id=guest.id,
        rating=payload.rating,
        comment=payload.comment,
        moderation_status=ModerationStatus.PENDING.value,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


def list_reviews(db: Session, status_filter: Optional[str] = None) -> list[Review]:
    stmt = select(Review)
    if status_filter:
        stmt = stmt.where(Review.moderation_status == status_filter)
    return list(db.scalars(stmt.order_by(Review.id.desc())).all())


def moderate_review(db: Session, review_id: int, payload: ReviewModerateRequest) -> Review:
    review = db.scalar(select(Review).where(Review.id == review_id))
    if not review:
        raise NotFoundError("Review not found")
    review.moderation_status = payload.moderation_status.value
    db.commit()
    db.refresh(review)
    return review


def submit_complaint(db: Session, payload: ComplaintCreate, actor: User) -> Complaint:
    guest = get_or_create_guest_for_user(db, actor)
    complaint = Complaint(
        guest_id=guest.id,
        booking_id=payload.booking_id,
        category=payload.category.strip(),
        description=payload.description.strip(),
        complaint_status=ComplaintStatus.OPEN.value,
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


def list_complaints(db: Session, guest_id: Optional[int] = None) -> list[Complaint]:
    stmt = select(Complaint)
    if guest_id is not None:
        stmt = stmt.where(Complaint.guest_id == guest_id)
    return list(db.scalars(stmt.order_by(Complaint.id.desc())).all())


def update_complaint(
    db: Session, complaint_id: int, payload: ComplaintUpdateRequest
) -> Complaint:
    complaint = db.scalar(select(Complaint).where(Complaint.id == complaint_id))
    if not complaint:
        raise NotFoundError("Complaint not found")
    if payload.complaint_status is not None:
        complaint.complaint_status = payload.complaint_status.value
    if payload.assigned_to is not None:
        complaint.assigned_to = payload.assigned_to
    if payload.resolution_note is not None:
        complaint.resolution_note = payload.resolution_note
    db.commit()
    db.refresh(complaint)
    return complaint
