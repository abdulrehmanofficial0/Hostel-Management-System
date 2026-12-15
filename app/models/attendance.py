from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import AttendanceStatus
from app.models.base import Base, BigIntPK, BigIntType

if TYPE_CHECKING:
    from app.models.employee import Employee


class Attendance(Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("employees.id", ondelete="CASCADE"), index=True, nullable=False
    )
    check_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    check_out_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    attendance_status: Mapped[str] = mapped_column(
        String(30), default=AttendanceStatus.PRESENT.value, nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    employee: Mapped["Employee"] = relationship("Employee", back_populates="attendance_records")
