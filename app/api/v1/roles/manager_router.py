from datetime import date, timedelta
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import BookingStatus, ModerationStatus, RoleName
from app.models.booking import Booking
from app.models.user import User
from app.schemas.booking import BookingOut
from app.schemas.maintenance import DamageBillingRequest, DamageReportOut
from app.schemas.payment import RefundApproveRequest, RefundOut
from app.schemas.review import ReviewOut
from app.services import maintenance_service, payment_service, report_service, review_service


router = APIRouter(
    dependencies=[Depends(require_roles(RoleName.HOTEL_MANAGER.value, RoleName.SUPER_ADMIN.value))]
)


@router.get("/dashboard")
def manager_dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.operations.view")),
) -> dict:
    today = date.today()
    ops = report_service.get_operational_summary(db)
    kpis = report_service.get_occupancy_kpis(db, today, today + timedelta(days=1))
    return {"operations": ops.model_dump(), "today_kpis": kpis.model_dump()}


@router.get("/arrivals", response_model=List[BookingOut])
def get_expected_arrivals(
    target_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("booking.view")),
) -> List[BookingOut]:
    rows = list(
        db.scalars(
            select(Booking).where(
                Booking.check_in_date == target_date,
                Booking.booking_status.in_([BookingStatus.CONFIRMED.value, BookingStatus.PENDING.value]),
            )
        ).all()
    )
    return [BookingOut.model_validate(b) for b in rows]


@router.get("/departures", response_model=List[BookingOut])
def get_expected_departures(
    target_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("booking.view")),
) -> List[BookingOut]:
    rows = list(
        db.scalars(
            select(Booking).where(
                Booking.check_out_date == target_date,
                Booking.booking_status == BookingStatus.CHECKED_IN.value,
            )
        ).all()
    )
    return [BookingOut.model_validate(b) for b in rows]


@router.get("/approvals")
def get_pending_approvals(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("payment.refund.approve")),
) -> dict:
    refunds = [
        RefundOut.model_validate(r).model_dump()
        for r in payment_service.list_pending_refunds(db)
    ]
    reviews = [
        ReviewOut.model_validate(rv).model_dump()
        for rv in review_service.list_reviews(db, status_filter=ModerationStatus.PENDING.value)
    ]
    return {"pending_refunds": refunds, "pending_reviews": reviews}


@router.post("/refunds/{refund_id}/approve", response_model=RefundOut)
def approve_refund(
    refund_id: int,
    payload: RefundApproveRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("payment.refund.approve")),
) -> RefundOut:
    return RefundOut.model_validate(
        payment_service.approve_or_reject_refund(db, refund_id, payload, actor)
    )


@router.get("/performance")
def get_hotel_performance(
    start_date: date = Query(default_factory=lambda: date.today() - timedelta(days=30)),
    end_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.operations.view")),
) -> dict:
    kpis = report_service.get_occupancy_kpis(db, start_date, end_date)
    revenue = report_service.get_revenue_summary(db, start_date, end_date)
    return {"occupancy_kpis": kpis.model_dump(), "revenue_summary": revenue.model_dump()}


@router.get("/damage-reports", response_model=List[DamageReportOut])
def get_damage_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("maintenance.view")),
) -> List[DamageReportOut]:
    return maintenance_service.list_damage_reports(db)


@router.post("/damage-reports/{request_id}/bill-guest", response_model=DamageReportOut)
def bill_damage_to_guest(
    request_id: int,
    payload: DamageBillingRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("folio.charge.add")),
) -> DamageReportOut:
    return maintenance_service.bill_damage_to_guest_folio(db, request_id, payload, actor)
