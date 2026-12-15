from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.constants import ComplaintStatus, ModerationStatus
from app.schemas.common import ORMBaseSchema


class ReviewCreate(BaseModel):
    booking_id: int
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=2000)


class ReviewModerateRequest(BaseModel):
    moderation_status: ModerationStatus


class ReviewOut(ORMBaseSchema):
    id: int
    booking_id: int
    guest_id: int
    rating: int
    comment: Optional[str] = None
    moderation_status: str
    created_at: datetime


class ComplaintCreate(BaseModel):
    booking_id: Optional[int] = None
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=5, max_length=2000)


class ComplaintUpdateRequest(BaseModel):
    complaint_status: Optional[ComplaintStatus] = None
    assigned_to: Optional[int] = None
    resolution_note: Optional[str] = None


class ComplaintOut(ORMBaseSchema):
    id: int
    guest_id: Optional[int] = None
    booking_id: Optional[int] = None
    category: str
    description: str
    complaint_status: str
    assigned_to: Optional[int] = None
    resolution_note: Optional[str] = None
    created_at: datetime
