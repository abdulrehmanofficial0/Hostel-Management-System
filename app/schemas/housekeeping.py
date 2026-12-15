from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.core.constants import (
    HousekeepingTaskStatus,
    HousekeepingTaskType,
    InspectionStatus,
    Priority,
)
from app.schemas.common import ORMBaseSchema


class HousekeepingTaskCreate(BaseModel):
    room_id: int
    booking_id: Optional[int] = None
    assigned_to: Optional[int] = None
    task_type: HousekeepingTaskType = HousekeepingTaskType.STAYOVER_SERVICE
    priority: Priority = Priority.MEDIUM
    due_at: Optional[datetime] = None
    notes: Optional[str] = None


class HousekeepingTaskStatusUpdate(BaseModel):
    task_status: HousekeepingTaskStatus
    notes: Optional[str] = None


class HousekeepingTaskAssign(BaseModel):
    assigned_to: int


class HousekeepingTaskOut(ORMBaseSchema):
    id: int
    room_id: int
    booking_id: Optional[int] = None
    assigned_to: Optional[int] = None
    task_type: str
    priority: str
    task_status: str
    due_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime


class RoomInspectionCreate(BaseModel):
    task_id: Optional[int] = None
    inspection_status: InspectionStatus
    checklist: Dict[str, Any] = Field(
        default_factory=lambda: {
            "bed_clean": True,
            "bathroom_clean": True,
            "towels_available": True,
            "air_conditioning_working": True,
        }
    )
    notes: Optional[str] = None


class RoomInspectionOut(ORMBaseSchema):
    id: int
    room_id: int
    task_id: Optional[int] = None
    inspected_by: int
    inspection_status: str
    checklist: Dict[str, Any]
    notes: Optional[str] = None
    inspected_at: datetime
