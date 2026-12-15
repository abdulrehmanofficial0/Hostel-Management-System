from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.notification import NotificationOut
from app.services import notification_service


router = APIRouter()


@router.get("", response_model=List[NotificationOut])
def get_my_notifications(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> List[NotificationOut]:
    return [
        NotificationOut.model_validate(n)
        for n in notification_service.list_user_notifications(db, actor.id)
    ]


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> NotificationOut:
    return NotificationOut.model_validate(
        notification_service.mark_notification_read(db, actor.id, notification_id)
    )
