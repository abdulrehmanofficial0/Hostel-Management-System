from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.core.constants import RoleName
from app.models.user import User
from app.schemas.housekeeping import (
    HousekeepingTaskAssign,
    HousekeepingTaskCreate,
    HousekeepingTaskOut,
    HousekeepingTaskStatusUpdate,
    RoomInspectionCreate,
    RoomInspectionOut,
)
from app.services import housekeeping_service


router = APIRouter()


@router.get("/tasks", response_model=List[HousekeepingTaskOut])
def list_tasks(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.view")),
) -> List[HousekeepingTaskOut]:
    elevated = (
        RoleName.SUPER_ADMIN.value in actor.role_names
        or "housekeeping.assign" in actor.permission_codes
    )
    tasks = housekeeping_service.list_housekeeping_tasks(
        db,
        assigned_to=None if elevated else actor.id,
        status_filter=status_filter,
    )
    return [HousekeepingTaskOut.model_validate(t) for t in tasks]


@router.post("/tasks", response_model=HousekeepingTaskOut, status_code=201)
def create_task(
    payload: HousekeepingTaskCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.assign")),
) -> HousekeepingTaskOut:
    return HousekeepingTaskOut.model_validate(
        housekeeping_service.create_housekeeping_task(db, payload, actor)
    )


@router.patch("/tasks/{task_id}/assign", response_model=HousekeepingTaskOut)
def assign_task(
    task_id: int,
    payload: HousekeepingTaskAssign,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.assign")),
) -> HousekeepingTaskOut:
    return HousekeepingTaskOut.model_validate(
        housekeeping_service.assign_housekeeping_task(db, task_id, payload.assigned_to, actor)
    )


@router.patch("/tasks/{task_id}/status", response_model=HousekeepingTaskOut)
def update_task_status(
    task_id: int,
    payload: HousekeepingTaskStatusUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.update")),
) -> HousekeepingTaskOut:
    return HousekeepingTaskOut.model_validate(
        housekeeping_service.update_housekeeping_task_status(db, task_id, payload, actor)
    )


@router.post("/rooms/{room_id}/inspection", response_model=RoomInspectionOut, status_code=201)
def inspect_room(
    room_id: int,
    payload: RoomInspectionCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.inspect")),
) -> RoomInspectionOut:
    return RoomInspectionOut.model_validate(
        housekeeping_service.submit_room_inspection(db, room_id, payload, actor)
    )
