from datetime import date, timedelta

from sqlalchemy import select

from app.core.constants import BookingStatus, NotificationChannel
from app.core.database import SessionLocal
from app.models.booking import Booking
from app.services.notification_service import create_notification
from app.tasks.celery_app import celery_app


@celery_app.task(name="hotelx.send_upcoming_checkin_reminders")
def send_upcoming_checkin_reminders() -> int:
    """Notify guests whose confirmed check-in is tomorrow."""
    tomorrow = date.today() + timedelta(days=1)
    db = SessionLocal()
    sent = 0
    try:
        bookings = list(
            db.scalars(
                select(Booking).where(
                    Booking.check_in_date == tomorrow,
                    Booking.booking_status == BookingStatus.CONFIRMED.value,
                )
            ).all()
        )
        for booking in bookings:
            if booking.guest and booking.guest.user_id:
                create_notification(
                    db,
                    user_id=booking.guest.user_id,
                    title="Upcoming Check-in Reminder",
                    message=f"We look forward to welcoming you tomorrow for booking {booking.booking_reference}.",
                    channel=NotificationChannel.IN_APP.value,
                    metadata={"booking_id": booking.id},
                )
                sent += 1
        db.commit()
        return sent
    finally:
        db.close()
