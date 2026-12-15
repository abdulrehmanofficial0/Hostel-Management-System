from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from app.core.exceptions import ValidationDomainError


def utc_now() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_naive() -> datetime:
    """Return naive UTC datetime for MySQL DATETIME columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_hotel_local(dt: datetime, tz_name: str = "UTC") -> datetime:
    """Convert a UTC datetime into the hotel's local timezone."""
    aware = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    return aware.astimezone(ZoneInfo(tz_name))


def validate_date_range(check_in_date: date, check_out_date: date) -> int:
    """Validate half-open stay interval [check_in, check_out) and return nights."""
    if check_out_date <= check_in_date:
        raise ValidationDomainError("Check-out date must be strictly after check-in date")
    return (check_out_date - check_in_date).days


def intervals_overlap(
    start_a: date,
    end_a: date,
    start_b: date,
    end_b: date,
) -> bool:
    """Return True if two half-open date ranges [start, end) overlap."""
    return start_a < end_b and end_a > start_b
