from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import AttendanceStatus, EmploymentStatus, ShiftStatus
from app.schemas.common import AppEmail, ORMBaseSchema


class DepartmentCreate(BaseModel):
    hotel_id: int = 1
    name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = None


class DepartmentOut(ORMBaseSchema):
    id: int
    hotel_id: int
    name: str
    description: Optional[str] = None


class EmployeeCreate(BaseModel):
    user_id: int
    department_id: Optional[int] = None
    job_title: str = Field(min_length=2, max_length=100)
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE
    hire_date: date
    monthly_salary: Decimal = Field(default=Decimal("0.00"), ge=0)
    emergency_contact: Optional[Dict[str, Any]] = None


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    is_active: Optional[bool] = None
    role_names: Optional[List[str]] = None
    department_id: Optional[int] = None
    job_title: Optional[str] = Field(default=None, min_length=2, max_length=100)
    employment_status: Optional[EmploymentStatus] = None
    hire_date: Optional[date] = None
    monthly_salary: Optional[Decimal] = Field(default=None, ge=0)


class StaffOnboardingCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: AppEmail
    phone: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    role_names: List[str] = Field(min_length=1)
    department_id: Optional[int] = None
    job_title: str = Field(min_length=2, max_length=100)
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE
    hire_date: date
    monthly_salary: Decimal = Field(default=Decimal("0.00"), ge=0)


class EmployeeOut(ORMBaseSchema):
    id: int
    user_id: int
    department_id: Optional[int] = None
    job_title: str
    employment_status: str
    hire_date: date
    monthly_salary: Decimal = Decimal("0.00")
    emergency_contact: Optional[Dict[str, Any]] = None


class ShiftCreate(BaseModel):
    employee_id: int
    shift_date: date
    start_time: datetime
    end_time: datetime
    shift_status: ShiftStatus = ShiftStatus.SCHEDULED


class ShiftOut(ORMBaseSchema):
    id: int
    employee_id: int
    shift_date: date
    start_time: datetime
    end_time: datetime
    shift_status: str


class AttendanceCreate(BaseModel):
    employee_id: int
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    attendance_status: AttendanceStatus = AttendanceStatus.PRESENT
    notes: Optional[str] = None


class AttendanceOut(ORMBaseSchema):
    id: int
    employee_id: int
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    attendance_status: str
    notes: Optional[str] = None


class SalaryPaymentCreate(BaseModel):
    user_id: int
    pay_month: str = Field(pattern=r"^\d{4}-\d{2}$")
    amount: Decimal = Field(gt=0)
    payment_date: Optional[date] = None
    payment_method: str = Field(default="bank_transfer", min_length=2, max_length=30)
    reference: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=500)
    record_expense: bool = True


class SalaryPaymentOut(BaseModel):
    id: int
    employee_id: int
    user_id: int
    full_name: str
    email: str
    job_title: str
    pay_month: str
    amount: Decimal
    payment_method: str
    reference: Optional[str] = None
    notes: Optional[str] = None
    paid_by: Optional[int] = None
    paid_at: datetime


class PayrollLedgerRowOut(BaseModel):
    user_id: int
    employee_id: Optional[int] = None
    full_name: str
    email: str
    roles: List[str] = []
    job_title: str
    department_name: Optional[str] = None
    monthly_salary: Decimal = Decimal("0.00")
    pay_month: str
    paid_amount: Decimal = Decimal("0.00")
    remaining_amount: Decimal = Decimal("0.00")
    payment_status: str
    payments_count: int = 0
    first_paid_at: Optional[datetime] = None
    last_paid_at: Optional[datetime] = None
    fully_paid_at: Optional[datetime] = None
    payments: List[SalaryPaymentOut] = []


class SelfAttendanceCheckIn(BaseModel):
    attendance_status: AttendanceStatus = AttendanceStatus.PRESENT
    notes: Optional[str] = Field(default=None, max_length=500)


class SelfAttendanceCheckOut(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=500)


class StaffAttendanceMarkRequest(BaseModel):
    user_id: int
    attendance_status: AttendanceStatus = AttendanceStatus.PRESENT
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class StaffDirectoryOut(BaseModel):
    user_id: int
    employee_id: Optional[int] = None
    full_name: str
    email: str
    phone: Optional[str] = None
    is_active: bool = True
    roles: List[str] = []
    job_title: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    employment_status: str = "active"
    hire_date: Optional[date] = None
    monthly_salary: Decimal = Decimal("0.00")


class StaffAttendanceDetailOut(BaseModel):
    id: int
    employee_id: int
    user_id: int
    full_name: str
    email: str
    roles: List[str] = []
    job_title: str
    department_name: Optional[str] = None
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    attendance_status: str
    notes: Optional[str] = None


class SalaryPaymentCreate(BaseModel):
    user_id: int
    pay_month: str = Field(pattern=r"^\d{4}-\d{2}$")
    amount: Decimal = Field(gt=0)
    payment_date: Optional[date] = None
    payment_method: str = Field(default="bank_transfer", min_length=2, max_length=30)
    reference: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=500)
    record_expense: bool = True


class SalaryPaymentOut(BaseModel):
    id: int
    employee_id: int
    user_id: int
    full_name: str
    email: str
    job_title: str
    pay_month: str
    amount: Decimal
    payment_method: str
    reference: Optional[str] = None
    notes: Optional[str] = None
    paid_by: Optional[int] = None
    paid_at: datetime


class PayrollLedgerRowOut(BaseModel):
    user_id: int
    employee_id: Optional[int] = None
    full_name: str
    email: str
    roles: List[str] = []
    job_title: str
    department_name: Optional[str] = None
    monthly_salary: Decimal = Decimal("0.00")
    pay_month: str
    paid_amount: Decimal = Decimal("0.00")
    remaining_amount: Decimal = Decimal("0.00")
    payment_status: str
    payments_count: int = 0
    first_paid_at: Optional[datetime] = None
    last_paid_at: Optional[datetime] = None
    fully_paid_at: Optional[datetime] = None
    payments: List[SalaryPaymentOut] = []
