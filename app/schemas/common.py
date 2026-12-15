import re
from datetime import datetime
from typing import Annotated, Any, Dict, Generic, List, Optional, TypeVar

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, WithJsonSchema


T = TypeVar("T")

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_app_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not _EMAIL_PATTERN.match(cleaned) or len(cleaned) > 255:
        raise ValueError("Invalid email address format")
    return cleaned


AppEmail = Annotated[
    str,
    AfterValidator(_validate_app_email),
    WithJsonSchema({"type": "string", "format": "email"}),
]


class ORMBaseSchema(BaseModel):
    """Base schema supporting ORM attribute hydration."""

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    success: bool = True
    message: str


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int


class AuditLogOut(ORMBaseSchema):
    id: int
    user_id: Optional[int] = None
    action: str
    entity_type: str
    entity_id: str
    before_data: Optional[Dict[str, Any]] = None
    after_data: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime


class DashboardCardMetric(BaseModel):
    label: str
    value: Any
    hint: Optional[str] = None


class PaginationQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
