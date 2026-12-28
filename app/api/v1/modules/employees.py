from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.models.user import User
from app.schemas.employee import (
    DepartmentCreate,
    DepartmentOut,
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
    PayrollLedgerRowOut,
    SalaryPaymentCreate,
    SalaryPaymentOut,
    ShiftCreate,
    ShiftOut,
    StaffDirectoryOut,
    StaffOnboardingCreate,
)
from app.services import employee_service


router = APIRouter()


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[DepartmentOut]:
    return [DepartmentOut.model_validate(d) for d in employee_service.list_departments(db)]


@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.manage")),
) -> DepartmentOut:
    return DepartmentOut.model_validate(employee_service.create_department(db, payload))


@router.get("", response_model=List[EmployeeOut])
def list_employees(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[EmployeeOut]:
    return [EmployeeOut.model_validate(e) for e in employee_service.list_employees(db)]


@router.post("", response_model=EmployeeOut, status_code=201)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.manage")),
) -> EmployeeOut:
    return EmployeeOut.model_validate(employee_service.create_employee(db, payload))


@router.get("/roster", response_model=List[StaffDirectoryOut])
def get_staff_roster(
    include_inactive: bool = True,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[StaffDirectoryOut]:
    return employee_service.list_staff_directory(db, include_inactive=include_inactive)


@router.post("/staff", response_model=StaffDirectoryOut, status_code=201)
def onboard_staff_member(
    payload: StaffOnboardingCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("staff.manage")),
) -> StaffDirectoryOut:
    return employee_service.create_staff_with_salary(db, payload, actor)


@router.put("/by-user/{user_id}", response_model=StaffDirectoryOut)
def update_staff_member(
    user_id: int,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("staff.manage")),
) -> StaffDirectoryOut:
    return employee_service.update_staff_by_user_id(db, user_id, payload, actor)


@router.get("/shifts", response_model=List[ShiftOut])
def list_shifts(
    employee_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[ShiftOut]:
    return [
        ShiftOut.model_validate(s)
        for s in employee_service.list_shifts(db, employee_id=employee_id)
    ]


@router.post("/shifts", response_model=ShiftOut, status_code=201)
def create_shift(
    payload: ShiftCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.manage")),
) -> ShiftOut:
    return ShiftOut.model_validate(employee_service.create_shift(db, payload))


@router.get("/payroll", response_model=List[PayrollLedgerRowOut])
def get_monthly_payroll_ledger(
    pay_month: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[PayrollLedgerRowOut]:
    return employee_service.list_payroll_ledger(db, pay_month=pay_month)


@router.post("/payroll/pay", response_model=SalaryPaymentOut, status_code=201)
def pay_staff_salary(
    payload: SalaryPaymentCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("staff.manage")),
) -> SalaryPaymentOut:
    return employee_service.pay_staff_salary(db, payload, actor)


@router.get("/payroll/history", response_model=List[SalaryPaymentOut])
def list_salary_payment_history(
    pay_month: Optional[str] = None,
    user_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.view")),
) -> List[SalaryPaymentOut]:
    return employee_service.list_salary_payments(db, pay_month=pay_month, user_id=user_id)
