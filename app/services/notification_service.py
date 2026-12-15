import logging
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import NotificationChannel, NotificationStatus
from app.core.exceptions import NotFoundError
from app.models.notification import Notification
from app.models.user import User
from app.utils.date_time import utc_now_naive


logger = logging.getLogger("hotelx.notifications")


def create_notification(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    channel: str = NotificationChannel.IN_APP.value,
    metadata: Optional[Dict[str, Any]] = None,
) -> Notification:
    """Persist an in-app/email notification safely without failing core workflows."""
    note = Notification(
        user_id=user_id,
        title=title,
        message=message,
        channel=channel,
        notification_status=NotificationStatus.SENT.value,
        metadata_json=metadata,
    )
    db.add(note)
    return note


def notify_roles(
    db: Session,
    role_names: list[str],
    *,
    title: str,
    message: str,
    metadata: Optional[Dict[str, Any]] = None,
    exclude_user_id: Optional[int] = None,
) -> int:
    """Send in-app notification to all active users having any of the specified roles."""
    target_set = set(role_names)
    users = list(
        db.scalars(
            select(User).options(selectinload(User.roles)).where(User.is_active.is_(True))
        ).all()
    )
    count = 0
    for u in users:
        if exclude_user_id is not None and u.id == exclude_user_id:
            continue
        if set(u.role_names) & target_set:
            create_notification(
                db,
                user_id=u.id,
                title=title,
                message=message,
                channel=NotificationChannel.IN_APP.value,
                metadata=metadata,
            )
            count += 1
    return count


def dispatch_email_best_effort(
    recipient_email: Optional[str],
    subject: str,
    body: str,
) -> None:
    """Best-effort email dispatch hook; failures are logged and never roll back business state."""
    if not recipient_email:
        return
    try:
        from app.tasks.email_tasks import queue_or_send_email

        queue_or_send_email(recipient_email=recipient_email, subject=subject, body=body)
    except Exception:
        logger.warning("Non-fatal notification dispatch failure for %s", recipient_email)


def list_user_notifications(db: Session, user_id: int, limit: int = 50) -> list[Notification]:
    stmt = (
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.id.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def mark_notification_read(db: Session, user_id: int, notification_id: int) -> Notification:
    note = db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user_id
        )
    )
    if not note:
        raise NotFoundError("Notification not found")
    note.notification_status = NotificationStatus.READ.value
    if note.read_at is None:
        note.read_at = utc_now_naive()
    db.commit()
    db.refresh(note)
    return note
