from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import AttendanceStatus, RoleName
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.attendance import Attendance
from app.models.employee import Department, Employee, Shift
from app.models.role import Role
from app.models.user import User
from app.schemas.employee import (
    AttendanceCreate,
    DepartmentCreate,
    EmployeeCreate,
    EmployeeUpdate,
    SelfAttendanceCheckIn,
    SelfAttendanceCheckOut,
    ShiftCreate,
    StaffAttendanceDetailOut,
    StaffAttendanceMarkRequest,
    StaffDirectoryOut,
    StaffOnboardingCreate,
)
from app.schemas.user import UserCreate, UserUpdate
from app.services import user_service
from app.services.audit_service import record_audit_log
from app.utils.date_time import utc_now_naive
from app.utils.money import round_money, to_decimal


def list_departments(db: Session, hotel_id: int = 1) -> list[Department]:
    return list(
        db.scalars(select(Department).where(Department.hotel_id == hotel_id).order_by(Department.name)).all()
    )


def create_department(db: Session, payload: DepartmentCreate) -> Department:
    dept = Department(
        hotel_id=payload.hotel_id,
        name=payload.name.strip(),
        description=payload.description,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


def list_employees(db: Session) -> list[Employee]:
    return list(db.scalars(select(Employee).order_by(Employee.id.desc())).all())


def create_employee(db: Session, payload: EmployeeCreate) -> Employee:
    user = db.scalar(select(User).where(User.id == payload.user_id))
    if not user:
        raise NotFoundError("User not found")
    if db.scalar(select(Employee).where(Employee.user_id == payload.user_id)):
        raise ConflictError("Employee profile already exists for this user")

    emp = Employee(
        user_id=payload.user_id,
        department_id=payload.department_id,
        job_title=payload.job_title.strip(),
        employment_status=payload.employment_status.value,
        hire_date=payload.hire_date,
        monthly_salary=round_money(to_decimal(payload.monthly_salary)),
        emergency_contact=payload.emergency_contact,
    )
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return emp


def _to_staff_directory_out(user: User, emp: Optional[Employee]) -> StaffDirectoryOut:
    return StaffDirectoryOut(
        user_id=user.id,
        employee_id=emp.id if emp else None,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        is_active=user.is_active,
        roles=user.role_names,
        job_title=emp.job_title if emp else (user.role_names[0].replace("_", " ").title() if user.role_names else "Staff"),
        department_id=emp.department_id if emp else None,
        department_name=emp.department.name if (emp and emp.department) else None,
        employment_status=emp.employment_status if emp else ("active" if user.is_active else "suspended"),
        hire_date=emp.hire_date if emp else None,
        monthly_salary=to_decimal(emp.monthly_salary) if emp else Decimal("0.00"),
    )


def create_staff_with_salary(
    db: Session, payload: StaffOnboardingCreate, actor: User
) -> StaffDirectoryOut:
    user = user_service.create_user(
        db,
        UserCreate(
            full_name=payload.full_name,
            email=payload.email,
            phone=payload.phone,
            password=payload.password,
            is_active=True,
            role_names=payload.role_names,
        ),
        actor_id=actor.id,
    )
    emp = Employee(
        user_id=user.id,
        department_id=payload.department_id,
        job_title=payload.job_title.strip(),
        employment_status=payload.employment_status.value,
        hire_date=payload.hire_date,
        monthly_salary=round_money(to_decimal(payload.monthly_salary)),
    )
    db.add(emp)
    db.flush()
    record_audit_log(
        db,
        user_id=actor.id,
        action="staff.onboarded",
        entity_type="employee",
        entity_id=emp.id,
        after_data={"user_id": user.id, "job_title": emp.job_title, "monthly_salary": str(emp.monthly_salary)},
    )
    db.commit()
    db.refresh(emp)
    return _to_staff_directory_out(user, emp)


def update_staff_by_user_id(
    db: Session, user_id: int, payload: EmployeeUpdate, actor: User
) -> StaffDirectoryOut:
    user = db.scalar(
        select(User)
        .options(selectinload(User.roles), selectinload(User.employee_profile).selectinload(Employee.department))
        .where(User.id == user_id)
    )
    if not user:
        raise NotFoundError("Staff user not found")

    if payload.full_name is not None or payload.phone is not None or payload.is_active is not None:
        user = user_service.update_user(
            db,
            user.id,
            UserUpdate(
                full_name=payload.full_name,
                phone=payload.phone,
                is_active=payload.is_active,
            ),
            actor_id=actor.id,
        )
    if payload.role_names is not None and len(payload.role_names) > 0:
        user = user_service.assign_user_roles(db, user.id, payload.role_names, actor_id=actor.id)

    emp = get_or_create_employee_for_user(db, user)
    before = {"job_title": emp.job_title, "monthly_salary": str(emp.monthly_salary), "department_id": emp.department_id}

    if payload.department_id is not None:
        emp.department_id = payload.department_id or None
    if payload.job_title is not None:
        emp.job_title = payload.job_title.strip()
    if payload.employment_status is not None:
        emp.employment_status = payload.employment_status.value
    if payload.hire_date is not None:
        emp.hire_date = payload.hire_date
    if payload.monthly_salary is not None:
        emp.monthly_salary = round_money(to_decimal(payload.monthly_salary))

    record_audit_log(
        db,
        user_id=actor.id,
        action="staff.updated",
        entity_type="employee",
        entity_id=emp.id,
        before_data=before,
        after_data={"job_title": emp.job_title, "monthly_salary": str(emp.monthly_salary), "department_id": emp.department_id},
    )
    db.commit()
    refreshed_user = db.scalar(
        select(User)
        .options(selectinload(User.roles), selectinload(User.employee_profile).selectinload(Employee.department))
        .where(User.id == user.id)
    )
    return _to_staff_directory_out(
        refreshed_user or user,
        (refreshed_user.employee_profile if refreshed_user else None) or emp,
    )


def create_shift(db: Session, payload: ShiftCreate) -> Shift:
    if not db.scalar(select(Employee).where(Employee.id == payload.employee_id)):
        raise NotFoundError("Employee not found")
    if payload.end_time <= payload.start_time:
        raise ValidationDomainError("Shift end_time must be after start_time")
    shift = Shift(
        employee_id=payload.employee_id,
        shift_date=payload.shift_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        shift_status=payload.shift_status.value,
    )
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift


def list_shifts(db: Session, employee_id: Optional[int] = None) -> list[Shift]:
    stmt = select(Shift)
    if employee_id is not None:
        stmt = stmt.where(Shift.employee_id == employee_id)
    return list(db.scalars(stmt.order_by(Shift.shift_date.desc())).all())


def record_attendance(db: Session, payload: AttendanceCreate) -> Attendance:
    if not db.scalar(select(Employee).where(Employee.id == payload.employee_id)):
        raise NotFoundError("Employee not found")
    att = Attendance(
        employee_id=payload.employee_id,
        check_in_at=payload.check_in_at or utc_now_naive(),
        check_out_at=payload.check_out_at,
        attendance_status=payload.attendance_status.value,
        notes=payload.notes,
    )
    db.add(att)
    db.commit()
    db.refresh(att)
    return att


def list_attendance(db: Session, employee_id: Optional[int] = None) -> list[Attendance]:
    stmt = select(Attendance)
    if employee_id is not None:
        stmt = stmt.where(Attendance.employee_id == employee_id)
    return list(db.scalars(stmt.order_by(Attendance.id.desc()).limit(100)).all())


def get_or_create_employee_for_user(db: Session, user: User) -> Employee:
    emp = db.scalar(select(Employee).where(Employee.user_id == user.id))
    if emp:
        return emp
    primary_role = user.role_names[0] if user.role_names else "staff"
    emp = Employee(
        user_id=user.id,
        job_title=primary_role.replace("_", " ").title(),
        hire_date=date.today(),
    )
    db.add(emp)
    db.flush()
    return emp


def _to_staff_attendance_detail(att: Attendance, emp: Employee, user: User, dept_name: Optional[str]) -> StaffAttendanceDetailOut:
    return StaffAttendanceDetailOut(
        id=att.id,
        employee_id=emp.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        roles=user.role_names,
        job_title=emp.job_title,
        department_name=dept_name,
        check_in_at=att.check_in_at,
        check_out_at=att.check_out_at,
        attendance_status=att.attendance_status,
        notes=att.notes,
    )


def list_my_attendance(db: Session, actor: User) -> list[StaffAttendanceDetailOut]:
    emp = get_or_create_employee_for_user(db, actor)
    db.commit()
    dept_name = emp.department.name if emp.department else None
    rows = list(
        db.scalars(
            select(Attendance)
            .where(Attendance.employee_id == emp.id)
            .order_by(Attendance.id.desc())
            .limit(60)
        ).all()
    )
    return [_to_staff_attendance_detail(a, emp, actor, dept_name) for a in rows]


def self_check_in(
    db: Session, payload: SelfAttendanceCheckIn, actor: User
) -> StaffAttendanceDetailOut:
    emp = get_or_create_employee_for_user(db, actor)
    today_start = datetime.combine(date.today(), datetime.min.time())
    open_today = db.scalar(
        select(Attendance).where(
            Attendance.employee_id == emp.id,
            Attendance.check_in_at >= today_start,
            Attendance.check_out_at.is_(None),
        )
    )
    if open_today:
        raise ConflictError("You are already checked in today; check out before starting a new shift")

    att = Attendance(
        employee_id=emp.id,
        check_in_at=utc_now_naive(),
        attendance_status=payload.attendance_status.value,
        notes=payload.notes,
    )
    db.add(att)
    db.flush()
    record_audit_log(
        db,
        user_id=actor.id,
        action="attendance.self_check_in",
        entity_type="attendance",
        entity_id=att.id,
        after_data={"employee_id": emp.id, "status": att.attendance_status},
    )
    db.commit()
    db.refresh(att)
    dept_name = emp.department.name if emp.department else None
    return _to_staff_attendance_detail(att, emp, actor, dept_name)


def self_check_out(
    db: Session, payload: SelfAttendanceCheckOut, actor: User
) -> StaffAttendanceDetailOut:
    emp = get_or_create_employee_for_user(db, actor)
    open_att = db.scalar(
        select(Attendance)
        .where(Attendance.employee_id == emp.id, Attendance.check_out_at.is_(None))
        .order_by(Attendance.id.desc())
    )
    if not open_att:
        raise ConflictError("No active check-in found to check out from")

    open_att.check_out_at = utc_now_naive()
    if payload.notes:
        open_att.notes = f"{open_att.notes} | {payload.notes}".strip(" |") if open_att.notes else payload.notes
    record_audit_log(
        db,
        user_id=actor.id,
        action="attendance.self_check_out",
        entity_type="attendance",
        entity_id=open_att.id,
    )
    db.commit()
    db.refresh(open_att)
    dept_name = emp.department.name if emp.department else None
    return _to_staff_attendance_detail(open_att, emp, actor, dept_name)


def list_staff_directory(db: Session, include_inactive: bool = False) -> list[StaffDirectoryOut]:
    stmt = (
        select(User)
        .options(selectinload(User.roles), selectinload(User.employee_profile).selectinload(Employee.department))
        .order_by(User.id)
    )
    if not include_inactive:
        stmt = stmt.where(User.is_active.is_(True))
    users = list(db.scalars(stmt).all())
    staff_roles = {r.value for r in RoleName if r != RoleName.CUSTOMER}
    out: list[StaffDirectoryOut] = []
    for u in users:
        if not (set(u.role_names) & staff_roles):
            continue
        out.append(_to_staff_directory_out(u, u.employee_profile))
    return out


def list_all_staff_attendance(
    db: Session, user_id: Optional[int] = None, limit: int = 120
) -> list[StaffAttendanceDetailOut]:
    stmt = (
        select(Attendance)
        .options(
            selectinload(Attendance.employee)
            .selectinload(Employee.user)
            .selectinload(User.roles),
            selectinload(Attendance.employee).selectinload(Employee.department),
        )
        .order_by(Attendance.id.desc())
        .limit(limit)
    )
    if user_id is not None:
        stmt = stmt.join(Employee, Employee.id == Attendance.employee_id).where(Employee.user_id == user_id)
    rows = list(db.scalars(stmt).all())
    result: list[StaffAttendanceDetailOut] = []
    for att in rows:
        emp = att.employee
        u = emp.user if emp else None
        if not emp or not u:
            continue
        dept_name = emp.department.name if emp.department else None
        result.append(_to_staff_attendance_detail(att, emp, u, dept_name))
    return result


def mark_staff_attendance_by_manager(
    db: Session, payload: StaffAttendanceMarkRequest, actor: User
) -> StaffAttendanceDetailOut:
    target_user = db.scalar(
        select(User).options(selectinload(User.roles)).where(User.id == payload.user_id)
    )
    if not target_user:
        raise NotFoundError("Target staff user not found")

    emp = get_or_create_employee_for_user(db, target_user)
    att = Attendance(
        employee_id=emp.id,
        check_in_at=payload.check_in_at or utc_now_naive(),
        check_out_at=payload.check_out_at,
        attendance_status=payload.attendance_status.value,
        notes=payload.notes,
    )
    db.add(att)
    db.flush()
    record_audit_log(
        db,
        user_id=actor.id,
        action="attendance.marked_by_supervisor",
        entity_type="attendance",
        entity_id=att.id,
        after_data={
            "target_user_id": target_user.id,
            "status": att.attendance_status,
        },
    )
    db.commit()
    db.refresh(att)
    dept_name = emp.department.name if emp.department else None
    return _to_staff_attendance_detail(att, emp, target_user, dept_name)
