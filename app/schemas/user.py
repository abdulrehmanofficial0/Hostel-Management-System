from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import AppEmail, ORMBaseSchema


class PermissionCreate(BaseModel):
    code: str = Field(min_length=3, max_length=120)
    description: Optional[str] = Field(default=None, max_length=255)


class PermissionOut(ORMBaseSchema):
    id: int
    code: str
    description: Optional[str] = None


class RoleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=255)
    permission_codes: List[str] = []


class RoleUpdate(BaseModel):
    description: Optional[str] = Field(default=None, max_length=255)
    permission_codes: Optional[List[str]] = None


class RoleOut(ORMBaseSchema):
    id: int
    name: str
    description: Optional[str] = None
    permissions: List[PermissionOut] = []


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: AppEmail
    phone: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    is_active: bool = True
    role_names: List[str] = Field(default_factory=lambda: ["customer"])


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    is_active: Optional[bool] = None


class AssignRolesRequest(BaseModel):
    role_names: List[str] = Field(min_length=1)


class UserOut(ORMBaseSchema):
    id: int
    full_name: str
    email: AppEmail
    phone: Optional[str] = None
    is_active: bool
    email_verified_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    created_at: datetime
    role_names: List[str] = []
