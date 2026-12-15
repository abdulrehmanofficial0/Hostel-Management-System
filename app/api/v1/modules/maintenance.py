from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.core.constants import RoleName
from app.models.user import User
from app.schemas.maintenance import (
    DamageBillingRequest,
    DamageReportOut,
    MaintenanceCompleteRequest,
    MaintenanceLogCreate,
    MaintenanceLogOut,
    MaintenanceRequestCreate,
    MaintenanceRequestOut,
    MaintenanceRequestUpdate,
)
from app.services import maintenance_service


router = APIRouter()


@router.get("/damage-reports", response_model=List[DamageReportOut])
def list_damage_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("maintenance.view")),
) -> List[DamageReportOut]:
    return maintenance_service.list_damage_reports(db)


@router.post("/damage-reports/{request_id}/bill-guest", response_model=DamageReportOut)
def bill_damage_to_guest(
    request_id: int,
    payload: DamageBillingRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("folio.charge.add")),
) -> DamageReportOut:
    return maintenance_service.bill_damage_to_guest_folio(db, request_id, payload, actor)


@router.get("/requests", response_model=List[MaintenanceRequestOut])
def list_requests(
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
def add_log(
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
