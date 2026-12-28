from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import Date, DateTime, ForeignKey, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import EmploymentStatus, ShiftStatus
from app.models.base import Base, BigIntPK, BigIntType, TimestampMixin
from app.utils.date_time import utc_now_naive

if TYPE_CHECKING:
    from app.models.attendance import Attendance
    from app.models.hotel import Hotel
    from app.models.user import User


class Department(TimestampMixin, Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    hotel_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("hotels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    hotel: Mapped["Hotel"] = relationship("Hotel", back_populates="departments")
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="department")


class Employee(TimestampMixin, Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    department_id: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("departments.id", ondelete="SET NULL"), index=True, nullable=True
    )
    job_title: Mapped[str] = mapped_column(String(100), nullable=False)
    employment_status: Mapped[str] = mapped_column(
        String(30), default=EmploymentStatus.ACTIVE.value, nullable=False
    )
    hire_date: Mapped[date] = mapped_column(Date, nullable=False)
    monthly_salary: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    emergency_contact: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="employee_profile")
    department: Mapped[Optional["Department"]] = relationship(
        "Department", back_populates="employees"
    )
    shifts: Mapped[List["Shift"]] = relationship(
        "Shift", back_populates="employee", cascade="all, delete-orphan"
    )
    attendance_records: Mapped[List["Attendance"]] = relationship(
        "Attendance", back_populates="employee", cascade="all, delete-orphan"
    )
    salary_payments: Mapped[List["SalaryPayment"]] = relationship(
        "SalaryPayment", back_populates="employee", cascade="all, delete-orphan"
    )


class SalaryPayment(Base):
    __tablename__ = "salary_payments"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pay_month: Mapped[str] = mapped_column(String(7), index=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(30), default="bank_transfer", nullable=False)
    reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    paid_by: Mapped[Optional[int]] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    paid_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, nullable=False)

    employee: Mapped["Employee"] = relationship("Employee", back_populates="salary_payments")


class Shift(Base):
    __tablename__ = "shifts"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False
    )
    shift_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    shift_status: Mapped[str] = mapped_column(
        String(30), default=ShiftStatus.SCHEDULED.value, nullable=False
    )

    employee: Mapped["Employee"] = relationship("Employee", back_populates="shifts")
