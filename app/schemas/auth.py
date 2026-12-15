from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import AppEmail, ORMBaseSchema


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: AppEmail
    phone: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: AppEmail
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: AppEmail


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16)
    new_password: str = Field(min_length=8, max_length=128)


class TokenUserSummary(ORMBaseSchema):
    id: int
    full_name: str
    email: AppEmail
    phone: Optional[str] = None
    is_active: bool
    roles: List[str] = []
    permissions: List[str] = []
    last_login_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: TokenUserSummary
