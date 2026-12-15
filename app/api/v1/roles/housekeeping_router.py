from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import HousekeepingTaskStatus, RoleName
from app.models.user import User
from app.schemas.housekeeping import (
    HousekeepingTaskOut,
    HousekeepingTaskStatusUpdate,
    RoomInspectionCreate,
    RoomInspectionOut,
)
from app.schemas.maintenance import MaintenanceRequestCreate, MaintenanceRequestOut
from app.services import housekeeping_service, maintenance_service


router = APIRouter(
    dependencies=[
        Depends(
            require_roles(
                RoleName.HOUSEKEEPING.value,
                RoleName.HOTEL_MANAGER.value,
                RoleName.SUPER_ADMIN.value,
            )
        )
    ]
)


@router.get("/dashboard")
def housekeeping_dashboard(
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.view")),
) -> dict:
    is_manager = (
        RoleName.SUPER_ADMIN.value in actor.role_names
        or RoleName.HOTEL_MANAGER.value in actor.role_names
    )
    tasks = housekeeping_service.list_housekeeping_tasks(
        db, assigned_to=None if is_manager else actor.id
    )
    return {
        "total_tasks": len(tasks),
        "pending": sum(1 for t in tasks if t.task_status == HousekeepingTaskStatus.PENDING.value),
        "in_progress": sum(
            1 for t in tasks if t.task_status == HousekeepingTaskStatus.IN_PROGRESS.value
        ),
        "completed": sum(1 for t in tasks if t.task_status == HousekeepingTaskStatus.COMPLETED.value),
        "tasks": [HousekeepingTaskOut.model_validate(t).model_dump() for t in tasks[:20]],
    }


@router.get("/tasks", response_model=List[HousekeepingTaskOut])
def get_tasks(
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


@router.post("/tasks/{task_id}/complete", response_model=HousekeepingTaskOut)
def complete_task(
    task_id: int,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.update")),
) -> HousekeepingTaskOut:
    return HousekeepingTaskOut.model_validate(
        housekeeping_service.update_housekeeping_task_status(
            db,
            task_id,
            HousekeepingTaskStatusUpdate(
                task_status=HousekeepingTaskStatus.COMPLETED, notes=notes
            ),
            actor,
        )
    )


@router.post("/rooms/{room_id}/inspection", response_model=RoomInspectionOut, status_code=201)
def submit_inspection(
    room_id: int,
    payload: RoomInspectionCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("housekeeping.inspect")),
) -> RoomInspectionOut:
    return RoomInspectionOut.model_validate(
        housekeeping_service.submit_room_inspection(db, room_id, payload, actor)
    )


@router.post("/rooms/{room_id}/issue", response_model=MaintenanceRequestOut, status_code=201)
def report_room_issue(
    room_id: int,
    payload: MaintenanceRequestCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("maintenance.request")),
) -> MaintenanceRequestOut:
    payload.room_id = room_id
    return MaintenanceRequestOut.model_validate(
        maintenance_service.create_maintenance_request(db, payload, actor)
    )
