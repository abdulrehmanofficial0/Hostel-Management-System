from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utils.date_time import utc_now_naive


# Portable BIGINT for MySQL and INTEGER for SQLite autoincrement compatibility
BigIntPK = BigInteger().with_variant(Integer, "sqlite")
BigIntType = BigInteger().with_variant(Integer, "sqlite")

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base declarative class for all HotelX Pro ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    __table_args__: Any = {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"}


class TimestampMixin:
    """UTC created_at and updated_at audit timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now_naive, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now_naive, onupdate=utc_now_naive, nullable=False
    )


def mysql_table_args(*items: Any) -> tuple[Any, ...]:
    """Attach constraints/indexes plus InnoDB utf8mb4 options."""
    return (*items, {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"})
