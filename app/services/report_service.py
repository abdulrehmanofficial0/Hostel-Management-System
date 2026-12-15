from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import (
    BookingStatus,
    HousekeepingTaskStatus,
    MaintenanceRequestStatus,
    PaymentStatus,
    RefundStatus,
    RoomOperationalStatus,
)
from app.models.booking import Booking, BookingRoom
from app.models.expense import Expense
from app.models.folio import GuestFolio
from app.models.housekeeping import HousekeepingTask
from app.models.maintenance import MaintenanceRequest
from app.models.payment import Payment, Refund
from app.models.restaurant import FoodOrder
from app.models.room import Room
from app.models.room_type import RoomType
from app.schemas.report import (
    OccupancyKPIReport,
    OperationalSummaryReport,
    RevenueSummaryReport,
    RoomTypePerformanceItem,
)
from app.utils.date_time import validate_date_range
from app.utils.money import ZERO, round_money, to_decimal


def get_revenue_summary(
    db: Session, start_date: date, end_date: date, hotel_id: int = 1
) -> RevenueSummaryReport:
    if end_date < start_date:
        end_date = start_date
    start_dt = datetime.combine(start_date, datetime.min.time())
    end_dt = datetime.combine(end_date, datetime.max.time())

    payments = list(
        db.scalars(
            select(Payment).where(
                Payment.payment_status.in_(
                    [
                        PaymentStatus.PAID.value,
                        PaymentStatus.PARTIALLY_PAID.value,
                        PaymentStatus.PARTIALLY_REFUNDED.value,
                        PaymentStatus.REFUNDED.value,
                    ]
                ),
                Payment.paid_at >= start_dt,
                Payment.paid_at <= end_dt,
            )
        ).all()
    )
    by_method: dict[str, Decimal] = defaultdict(lambda: ZERO)
    total_collected = ZERO
    for pay in payments:
        amt = to_decimal(pay.amount)
        total_collected = round_money(total_collected + amt)
        by_method[pay.method] = round_money(by_method[pay.method] + amt)

    refunds = list(
        db.scalars(
            select(Refund).where(
                Refund.refund_status.in_([RefundStatus.APPROVED.value, RefundStatus.PROCESSED.value]),
                Refund.created_at >= start_dt,
                Refund.created_at <= end_dt,
            )
        ).all()
    )
    total_refunds = sum((to_decimal(r.amount) for r in refunds), ZERO)

    expenses = list(
        db.scalars(
            select(Expense).where(
                Expense.hotel_id == hotel_id,
                Expense.expense_date >= start_date,
                Expense.expense_date <= end_date,
            )
        ).all()
    )
    total_expenses = sum((to_decimal(e.amount) for e in expenses), ZERO)
    net_revenue = round_money(total_collected - total_refunds)

    return RevenueSummaryReport(
        start_date=start_date,
        end_date=end_date,
        total_payments_collected=total_collected,
        total_refunds_processed=total_refunds,
        net_revenue=net_revenue,
        total_expenses=total_expenses,
        net_operating_margin=round_money(net_revenue - total_expenses),
        by_payment_method=dict(by_method),
    )


def get_occupancy_kpis(
    db: Session, start_date: date, end_date: date, hotel_id: int = 1
) -> OccupancyKPIReport:
    # For single-day queries allow start_date == end_date as 1 night window
    if end_date <= start_date:
        days = 1
        effective_end = date.fromordinal(start_date.toordinal() + 1)
    else:
        days = validate_date_range(start_date, end_date)
        effective_end = end_date

    rooms = list(db.scalars(select(Room).where(Room.hotel_id == hotel_id)).all())
    sellable_rooms = [
        r for r in rooms if r.operational_status != RoomOperationalStatus.OUT_OF_SERVICE.value
    ]
    total_sellable = len(sellable_rooms)
    available_room_nights = total_sellable * days

    active_bookings = list(
        db.scalars(
            select(Booking).where(
                Booking.hotel_id == hotel_id,
                Booking.booking_status.in_(
                    [BookingStatus.CONFIRMED.value, BookingStatus.CHECKED_IN.value, BookingStatus.CHECKED_OUT.value]
                ),
                Booking.check_in_date < effective_end,
                Booking.check_out_date > start_date,
            )
        ).all()
    )

    occupied_nights = 0
    room_revenue = ZERO
    for booking in active_bookings:
        overlap_start = max(booking.check_in_date, start_date)
        overlap_end = min(booking.check_out_date, effective_end)
        overlap_days = max(0, (overlap_end - overlap_start).days)
        room_count = len(booking.booking_rooms)
        occupied_nights += overlap_days * room_count
        for br in booking.booking_rooms:
            room_revenue = round_money(room_revenue + (to_decimal(br.nightly_rate) * overlap_days))

    occupancy_pct = (
        round_money((Decimal(occupied_nights) / Decimal(available_room_nights)) * Decimal("100"))
        if available_room_nights > 0
        else ZERO
    )
    adr = (
        round_money(room_revenue / Decimal(occupied_nights))
        if occupied_nights > 0
        else ZERO
    )
    revpar = (
        round_money(room_revenue / Decimal(available_room_nights))
        if available_room_nights > 0
        else ZERO
    )

    all_in_period = list(
        db.scalars(
            select(Booking).where(
                Booking.hotel_id == hotel_id,
                Booking.check_in_date >= start_date,
                Booking.check_in_date <= effective_end,
            )
        ).all()
    )
    cancelled_count = sum(
        1 for b in all_in_period if b.booking_status == BookingStatus.CANCELLED.value
    )
    cancel_rate = (
        round_money((Decimal(cancelled_count) / Decimal(len(all_in_period))) * Decimal("100"))
        if all_in_period
        else ZERO
    )

    return OccupancyKPIReport(
        start_date=start_date,
        end_date=end_date,
        total_sellable_rooms=total_sellable,
        available_sellable_room_nights=available_room_nights,
        occupied_room_nights=occupied_nights,
        occupancy_rate_percent=occupancy_pct,
        room_revenue=room_revenue,
        adr=adr,
        revpar=revpar,
        cancellation_rate_percent=cancel_rate,
    )


def get_operational_summary(db: Session, hotel_id: int = 1) -> OperationalSummaryReport:
    today = date.today()
    arrivals_today = db.scalar(
        select(func.count(Booking.id)).where(
            Booking.hotel_id == hotel_id,
            Booking.check_in_date == today,
            Booking.booking_status.in_([BookingStatus.CONFIRMED.value, BookingStatus.PENDING.value]),
        )
    ) or 0
    departures_today = db.scalar(
        select(func.count(Booking.id)).where(
            Booking.hotel_id == hotel_id,
            Booking.check_out_date == today,
            Booking.booking_status == BookingStatus.CHECKED_IN.value,
        )
    ) or 0
    in_house = db.scalar(
        select(func.count(Booking.id)).where(
            Booking.hotel_id == hotel_id,
            Booking.booking_status == BookingStatus.CHECKED_IN.value,
        )
    ) or 0

    rooms = list(db.scalars(select(Room).where(Room.hotel_id == hotel_id)).all())
    by_status: dict[str, int] = defaultdict(int)
    for r in rooms:
        by_status[r.operational_status] += 1

    open_hk = db.scalar(
        select(func.count(HousekeepingTask.id)).where(
            HousekeepingTask.task_status.in_(
                [
                    HousekeepingTaskStatus.PENDING.value,
                    HousekeepingTaskStatus.IN_PROGRESS.value,
                    HousekeepingTaskStatus.INSPECTION_FAILED.value,
                ]
            )
        )
    ) or 0
    open_maint = db.scalar(
        select(func.count(MaintenanceRequest.id)).where(
            MaintenanceRequest.request_status.in_(
                [
                    MaintenanceRequestStatus.OPEN.value,
                    MaintenanceRequestStatus.ASSIGNED.value,
                    MaintenanceRequestStatus.IN_PROGRESS.value,
                ]
            )
        )
    ) or 0

    today_start = datetime.combine(today, datetime.min.time())
    orders_today = db.scalar(
        select(func.count(FoodOrder.id)).where(FoodOrder.created_at >= today_start)
    ) or 0

    # Room-type performance aggregation
    room_types = list(db.scalars(select(RoomType).where(RoomType.hotel_id == hotel_id)).all())
    perf_items: list[RoomTypePerformanceItem] = []
    for rt in room_types:
        brs = list(
            db.scalars(
                select(BookingRoom)
                .join(Room, Room.id == BookingRoom.room_id)
                .join(Booking, Booking.id == BookingRoom.booking_id)
                .where(
                    Room.room_type_id == rt.id,
                    Booking.booking_status.in_(
                        [
                            BookingStatus.CONFIRMED.value,
                            BookingStatus.CHECKED_IN.value,
                            BookingStatus.CHECKED_OUT.value,
                        ]
                    ),
                )
            ).all()
        )
        rev = sum((to_decimal(br.line_total) for br in brs), ZERO)
        perf_items.append(
            RoomTypePerformanceItem(
                room_type_id=rt.id,
                room_type_name=rt.name,
                bookings_count=len(brs),
                room_revenue=rev,
            )
        )

    return OperationalSummaryReport(
        arrivals_today=int(arrivals_today),
        departures_today=int(departures_today),
        in_house_guests=int(in_house),
        rooms_by_status=dict(by_status),
        open_housekeeping_tasks=int(open_hk),
        open_maintenance_requests=int(open_maint),
        restaurant_orders_today=int(orders_today),
        room_type_performance=perf_items,
    )


def get_outstanding_folios(db: Session) -> list[GuestFolio]:
    return list(
        db.scalars(
            select(GuestFolio)
            .where(GuestFolio.balance > ZERO)
            .order_by(GuestFolio.balance.desc())
        ).all()
    )
