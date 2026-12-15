from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, rate_limit
from app.core.exceptions import ValidationDomainError
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    TokenUserSummary,
)
from app.schemas.common import MessageResponse
from app.services import auth_service


router = APIRouter()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=201,
    dependencies=[Depends(rate_limit("auth_register"))],
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    ip = request.client.host if request.client else None
    return auth_service.register_customer(db, payload, ip_address=ip)


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit("auth_login"))],
)
async def login(
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate via JSON {email, password} or OAuth2 form {username, password}."""
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form = await request.form()
        email = str(form.get("username") or form.get("email") or "").strip()
        password = str(form.get("password") or "")
        payload = LoginRequest(email=email, password=password)
    else:
        try:
            body = await request.json()
        except Exception as exc:
            raise ValidationDomainError("Invalid login request body") from exc
        payload = LoginRequest.model_validate(body)

    ip = request.client.host if request.client else None
    return auth_service.authenticate_user(db, payload, ip_address=ip)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    return auth_service.refresh_access_token(db, payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    payload: LogoutRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    raw_refresh = payload.refresh_token if payload else None
    auth_service.logout_user(db, current_user, raw_refresh_token=raw_refresh, ip_address=ip)
    return MessageResponse(message="Logged out successfully")


@router.post(
    "/forgot-password",
    dependencies=[Depends(rate_limit("auth_forgot", max_attempts=5))],
)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> dict:
    dev_token = auth_service.request_password_reset(db, payload.email)
    response: dict = {
        "success": True,
        "message": "If an active account exists, password reset instructions have been issued.",
    }
    if dev_token:
        response["dev_reset_token"] = dev_token
    return response


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    auth_service.reset_password(db, payload.token, payload.new_password)
    return MessageResponse(message="Password has been reset; please sign in again.")


@router.get("/me", response_model=TokenUserSummary)
def get_me(current_user: User = Depends(get_current_user)) -> TokenUserSummary:
    return TokenUserSummary(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
        is_active=current_user.is_active,
        roles=current_user.role_names,
        permissions=current_user.permission_codes,
        last_login_at=current_user.last_login_at,
    )
