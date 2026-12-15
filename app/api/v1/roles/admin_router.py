from datetime import date, timedelta
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import RoleName
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.user_repository import get_user_by_id, list_users
from app.schemas.common import AuditLogOut
from app.schemas.hotel import HotelOut, HotelSettingsUpdate
from app.schemas.maintenance import DamageBillingRequest, DamageReportOut
from app.schemas.user import (
    AssignRolesRequest,
    PermissionCreate,
    PermissionOut,
    RoleCreate,
    RoleOut,
    RoleUpdate,
    UserCreate,
    UserOut,
    UserUpdate,
)
from app.services import audit_service, hotel_service, maintenance_service, report_service, user_service


router = APIRouter(dependencies=[Depends(require_roles(RoleName.SUPER_ADMIN.value))])


@router.get("/dashboard")
def admin_dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("report.operations.view")),
) -> dict:
    today = date.today()
    ops = report_service.get_operational_summary(db)
    rev = report_service.get_revenue_summary(db, today - timedelta(days=30), today)
    all_users = list_users(db, skip=0, limit=500)
    roles = user_service.list_roles(db)
    users_by_role: dict[str, int] = {r.name: 0 for r in roles}
    for u in all_users:
        for r_name in u.role_names:
            users_by_role[r_name] = users_by_role.get(r_name, 0) + 1
    return {
        "operations": ops.model_dump(),
        "revenue_30d": rev.model_dump(),
        "recent_audit_count": len(audit_service.list_audit_logs(db, limit=20)),
        "user_stats": {
            "total_users": len(all_users),
            "active_users": sum(1 for u in all_users if u.is_active),
            "users_by_role": users_by_role,
            "recent_users": [UserOut.model_validate(u).model_dump() for u in all_users[:8]],
        },
    }


@router.get("/users", response_model=List[UserOut])
def get_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("user.view")),
) -> List[UserOut]:
    return [UserOut.model_validate(u) for u in list_users(db, skip=skip, limit=limit, search=search)]


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("user.create")),
) -> UserOut:
    return UserOut.model_validate(user_service.create_user(db, payload, actor_id=actor.id))


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("user.view")),
) -> UserOut:
    user = get_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    return UserOut.model_validate(user)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("user.update")),
) -> UserOut:
    return UserOut.model_validate(
        user_service.update_user(db, user_id, payload, actor_id=actor.id)
    )


@router.post("/users/{user_id}/roles", response_model=UserOut)
def assign_roles(
    user_id: int,
    payload: AssignRolesRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("role.manage")),
) -> UserOut:
    return UserOut.model_validate(
        user_service.assign_user_roles(db, user_id, payload.role_names, actor_id=actor.id)
    )


@router.get("/roles", response_model=List[RoleOut])
def get_roles(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("role.manage")),
) -> List[RoleOut]:
    return [RoleOut.model_validate(r) for r in user_service.list_roles(db)]


@router.post("/roles", response_model=RoleOut, status_code=201)
def create_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("role.manage")),
) -> RoleOut:
    return RoleOut.model_validate(user_service.create_role(db, payload, actor_id=actor.id))


@router.patch("/roles/{role_id}", response_model=RoleOut)
def update_role(
    role_id: int,
    payload: RoleUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("role.manage")),
) -> RoleOut:
    return RoleOut.model_validate(
        user_service.update_role(db, role_id, payload, actor_id=actor.id)
    )


@router.get("/permissions", response_model=List[PermissionOut])
def get_permissions(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("role.manage")),
) -> List[PermissionOut]:
    return [PermissionOut.model_validate(p) for p in user_service.list_permissions(db)]


@router.post("/permissions", response_model=PermissionOut, status_code=201)
def create_permission(
    payload: PermissionCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("role.manage")),
) -> PermissionOut:
    return PermissionOut.model_validate(user_service.create_permission(db, payload))


@router.get("/settings", response_model=HotelOut)
def get_hotel_settings(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("hotel.view")),
) -> HotelOut:
    return HotelOut.model_validate(hotel_service.get_or_create_default_hotel(db))


@router.patch("/settings", response_model=HotelOut)
def update_hotel_settings(
    payload: HotelSettingsUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("hotel.settings.update")),
) -> HotelOut:
    return HotelOut.model_validate(
        hotel_service.update_hotel_settings(db, 1, payload, actor_id=actor.id)
    )


@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_audit_logs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("audit.view")),
) -> List[AuditLogOut]:
    return [AuditLogOut.model_validate(a) for a in audit_service.list_audit_logs(db, skip, limit)]


@router.get("/damage-reports", response_model=List[DamageReportOut])
def get_damage_reports(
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
