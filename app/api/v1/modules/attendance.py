from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions, require_roles
from app.core.constants import RoleName
from app.models.user import User
from app.schemas.employee import (
    AttendanceCreate,
    AttendanceOut,
    SelfAttendanceCheckIn,
    SelfAttendanceCheckOut,
    StaffAttendanceDetailOut,
    StaffAttendanceMarkRequest,
    StaffDirectoryOut,
)
from app.services import employee_service


router = APIRouter()

STAFF_ROLES = (
    RoleName.SUPER_ADMIN.value,
    RoleName.HOTEL_MANAGER.value,
    RoleName.RECEPTIONIST.value,
    RoleName.HOUSEKEEPING.value,
    RoleName.RESTAURANT.value,
    RoleName.ACCOUNTANT.value,
    RoleName.MAINTENANCE.value,
)


@router.get("/me", response_model=List[StaffAttendanceDetailOut])
def get_my_attendance(
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*STAFF_ROLES)),
) -> List[StaffAttendanceDetailOut]:
    return employee_service.list_my_attendance(db, actor)


@router.post("/me/check-in", response_model=StaffAttendanceDetailOut, status_code=201)
def my_check_in(
    payload: Optional[SelfAttendanceCheckIn] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*STAFF_ROLES)),
) -> StaffAttendanceDetailOut:
    return employee_service.self_check_in(db, payload or SelfAttendanceCheckIn(), actor)


@router.post("/me/check-out", response_model=StaffAttendanceDetailOut)
def my_check_out(
    payload: Optional[SelfAttendanceCheckOut] = None,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(*STAFF_ROLES)),
) -> StaffAttendanceDetailOut:
    return employee_service.self_check_out(db, payload or SelfAttendanceCheckOut(), actor)


@router.get("/staff/directory", response_model=List[StaffDirectoryOut])
def get_staff_directory(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[StaffDirectoryOut]:
    return employee_service.list_staff_directory(db)


@router.get("/staff", response_model=List[StaffAttendanceDetailOut])
def list_all_staff_attendance(
    user_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[StaffAttendanceDetailOut]:
    return employee_service.list_all_staff_attendance(db, user_id=user_id)


@router.post("/staff", response_model=StaffAttendanceDetailOut, status_code=201)
def mark_staff_attendance(
    payload: StaffAttendanceMarkRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("staff.manage")),
) -> StaffAttendanceDetailOut:
    return employee_service.mark_staff_attendance_by_manager(db, payload, actor)


@router.get("", response_model=List[AttendanceOut])
def list_attendance(
    employee_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[AttendanceOut]:
    return [
        AttendanceOut.model_validate(a)
        for a in employee_service.list_attendance(db, employee_id=employee_id)
    ]


@router.post("", response_model=AttendanceOut, status_code=201)
def record_attendance(
    payload: AttendanceCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.manage")),
) -> AttendanceOut:
    return AttendanceOut.model_validate(employee_service.record_attendance(db, payload))
