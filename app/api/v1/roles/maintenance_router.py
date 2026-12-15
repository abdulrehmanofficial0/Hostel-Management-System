from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import MaintenanceRequestStatus, RoleName
from app.models.user import User
from app.schemas.maintenance import (
    MaintenanceCompleteRequest,
    MaintenanceLogCreate,
    MaintenanceLogOut,
    MaintenanceRequestCreate,
    MaintenanceRequestOut,
    MaintenanceRequestUpdate,
)
from app.services import maintenance_service


router = APIRouter(
    dependencies=[
        Depends(
            require_roles(
                RoleName.MAINTENANCE.value,
                RoleName.HOTEL_MANAGER.value,
                RoleName.SUPER_ADMIN.value,
            )
        )
    ]
)


@router.get("/dashboard")
def maintenance_dashboard(
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("maintenance.view")),
) -> dict:
    elevated = (
        RoleName.SUPER_ADMIN.value in actor.role_names
        or "maintenance.assign" in actor.permission_codes
    )
    requests = maintenance_service.list_maintenance_requests(
        db, assigned_to=None if elevated else actor.id
    )
    return {
        "total_requests": len(requests),
        "open": sum(1 for r in requests if r.request_status == MaintenanceRequestStatus.OPEN.value),
        "in_progress": sum(
            1 for r in requests if r.request_status == MaintenanceRequestStatus.IN_PROGRESS.value
        ),
        "completed": sum(
            1 for r in requests if r.request_status == MaintenanceRequestStatus.COMPLETED.value
        ),
        "requests": [MaintenanceRequestOut.model_validate(r).model_dump() for r in requests[:20]],
    }


@router.get("/requests", response_model=List[MaintenanceRequestOut])
def get_requests(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("maintenance.view")),
) -> List[MaintenanceRequestOut]:
    elevated = (
        RoleName.SUPER_ADMIN.value in actor.role_names
        or "maintenance.assign" in actor.permission_codes
    )
    rows = maintenance_service.list_maintenance_requests(
        db,
        assigned_to=None if elevated else actor.id,
        status_filter=status_filter,
    )
    return [MaintenanceRequestOut.model_validate(r) for r in rows]


@router.post("/requests", response_model=MaintenanceRequestOut, status_code=201)
def create_request(
    payload: MaintenanceRequestCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("maintenance.request")),
) -> MaintenanceRequestOut:
    return MaintenanceRequestOut.model_validate(
        maintenance_service.create_maintenance_request(db, payload, actor)
    )


@router.patch("/requests/{request_id}", response_model=MaintenanceRequestOut)
def update_request(
    request_id: int,
    payload: MaintenanceRequestUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("maintenance.manage")),
) -> MaintenanceRequestOut:
    return MaintenanceRequestOut.model_validate(
        maintenance_service.update_maintenance_request(db, request_id, payload, actor)
    )


@router.post("/requests/{request_id}/logs", response_model=MaintenanceLogOut, status_code=201)
def add_work_log(
    request_id: int,
    payload: MaintenanceLogCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("maintenance.manage")),
) -> MaintenanceLogOut:
    return MaintenanceLogOut.model_validate(
        maintenance_service.add_maintenance_log(db, request_id, payload, actor)
    )


@router.post("/requests/{request_id}/complete", response_model=MaintenanceRequestOut)
def complete_request(
    request_id: int,
    payload: Optional[MaintenanceCompleteRequest] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("maintenance.manage")),
) -> MaintenanceRequestOut:
    return MaintenanceRequestOut.model_validate(
        maintenance_service.complete_maintenance_request(
            db, request_id, payload or MaintenanceCompleteRequest(), actor
        )
    )
