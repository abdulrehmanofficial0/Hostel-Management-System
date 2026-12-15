from datetime import datetime
from typing import Any, Dict, Optional

from app.schemas.common import ORMBaseSchema


class NotificationOut(ORMBaseSchema):
    id: int
    user_id: int
    title: str
    message: str
    channel: str
    notification_status: str
    metadata_json: Optional[Dict[str, Any]] = None
    read_at: Optional[datetime] = None
    created_at: datetime
