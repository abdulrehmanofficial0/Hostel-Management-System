from datetime import timedelta
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import RoleName
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    JWTError,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.guest import Guest
from app.models.role import Role
from app.models.token import PasswordResetToken, RefreshToken
from app.models.user import User
from app.repositories.user_repository import get_user_by_email, get_user_by_id
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    TokenUserSummary,
)
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification, dispatch_email_best_effort
from app.utils.date_time import utc_now_naive
from app.utils.validators import validate_phone


def _split_name(full_name: str) -> tuple[str, str]:
    parts = [part for part in full_name.strip().split() if part]
    if not parts:
        return "Guest", "User"
    if len(parts) == 1:
        return parts[0], "-"
    return parts[0], " ".join(parts[1:])


def _issue_token_pair(db: Session, user: User, family_id: Optional[str] = None) -> TokenResponse:
    roles = user.role_names
    permissions = user.permission_codes
    access_token = create_access_token(user.id, roles=roles, permissions=permissions)
    raw_refresh, jti, fam, expires_at = create_refresh_token(user.id, family_id=family_id)

    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            jti=jti,
            family_id=fam,
            expires_at=expires_at.replace(tzinfo=None),
        )
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=TokenUserSummary(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
            is_active=user.is_active,
            roles=roles,
            permissions=permissions,
            last_login_at=user.last_login_at,
        ),
    )


def register_customer(
    db: Session,
    payload: RegisterRequest,
    ip_address: Optional[str] = None,
) -> TokenResponse:
    email_norm = payload.email.strip().lower()
    if get_user_by_email(db, email_norm):
        raise ConflictError("An account with this email already exists")

    phone_clean = validate_phone(payload.phone)
    customer_role = db.scalar(select(Role).where(Role.name == RoleName.CUSTOMER.value))
    if not customer_role:
        customer_role = Role(name=RoleName.CUSTOMER.value, description="Hotel customer / guest")
        db.add(customer_role)
        db.flush()

    now = utc_now_naive()
    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        phone=phone_clean,
        password_hash=hash_password(payload.password),
        is_active=True,
        last_login_at=now,
    )
    user.roles.append(customer_role)
    db.add(user)
    db.flush()

    first_name, last_name = _split_name(user.full_name)
    guest = Guest(
        user_id=user.id,
        first_name=first_name,
        last_name=last_name,
        email=user.email,
        phone=phone_clean or "N/A",
    )
    db.add(guest)
    record_audit_log(
        db,
        user_id=user.id,
        action="auth.register",
        entity_type="user",
        entity_id=user.id,
        after_data={"email": user.email, "roles": [RoleName.CUSTOMER.value]},
        ip_address=ip_address,
    )
    admin_role = db.scalar(select(Role).where(Role.name == RoleName.SUPER_ADMIN.value))
    if admin_role:
        for admin_user in db.scalars(
            select(User).join(User.roles).where(Role.id == admin_role.id, User.is_active.is_(True))
        ).all():
            create_notification(
                db,
                user_id=admin_user.id,
                title="New User Signed Up",
                message=f"{user.full_name} ({user.email}) registered as customer.",
                metadata={"user_id": user.id, "email": user.email},
            )
    tokens = _issue_token_pair(db, user)
    db.commit()
    db.refresh(user)
    return tokens


def authenticate_user(
    db: Session,
    payload: LoginRequest,
    ip_address: Optional[str] = None,
) -> TokenResponse:
    email_norm = payload.email.strip().lower()
    user = get_user_by_email(db, email_norm)
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_log(
            db,
            user_id=user.id if user else None,
            action="auth.login_failed",
            entity_type="user",
            entity_id=email_norm,
            ip_address=ip_address,
        )
        db.commit()
        raise UnauthorizedError("Invalid email or password")

    if not user.is_active:
        raise UnauthorizedError("Account is deactivated; contact administrator")

    user.last_login_at = utc_now_naive()
    tokens = _issue_token_pair(db, user)
    record_audit_log(
        db,
        user_id=user.id,
        action="auth.login_success",
        entity_type="user",
        entity_id=user.id,
        ip_address=ip_address,
    )
    db.commit()
    return tokens


def refresh_access_token(
    db: Session,
    raw_refresh_token: str,
) -> TokenResponse:
    try:
        payload = decode_token(raw_refresh_token)
    except JWTError as exc:
        raise UnauthorizedError("Invalid or expired refresh token") from exc

    if payload.get("type") != "refresh" or not payload.get("jti"):
        raise UnauthorizedError("Invalid refresh token payload")

    token_rec = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token))
    )
    if not token_rec:
        raise UnauthorizedError("Refresh token not recognized")

    now = utc_now_naive()
    if token_rec.revoked_at is not None:
        # Refresh token reuse detected -> revoke entire token family
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token_rec.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        db.commit()
        raise UnauthorizedError("Refresh token has been revoked")

    if token_rec.expires_at < now:
        token_rec.revoked_at = now
        db.commit()
        raise UnauthorizedError("Refresh token has expired")

    user = get_user_by_id(db, token_rec.user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("Account is inactive or unavailable")

    new_tokens = _issue_token_pair(db, user, family_id=token_rec.family_id)
    new_payload = decode_token(new_tokens.refresh_token)
    token_rec.revoked_at = now
    token_rec.replaced_by_jti = new_payload.get("jti")
    db.commit()
    return new_tokens


def logout_user(
    db: Session,
    user: User,
    raw_refresh_token: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> None:
    now = utc_now_naive()
    if raw_refresh_token:
        token_rec = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(raw_refresh_token),
                RefreshToken.user_id == user.id,
            )
        )
        if token_rec and token_rec.revoked_at is None:
            token_rec.revoked_at = now
    else:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    record_audit_log(
        db,
        user_id=user.id,
        action="auth.logout",
        entity_type="user",
        entity_id=user.id,
        ip_address=ip_address,
    )
    db.commit()


def request_password_reset(db: Session, email: str) -> Optional[str]:
    user = get_user_by_email(db, email.strip().lower())
    if not user or not user.is_active:
        return None
    raw_token = generate_opaque_token()
    expires_at = utc_now_naive() + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=expires_at,
        )
    )
    record_audit_log(
        db,
        user_id=user.id,
        action="auth.forgot_password",
        entity_type="user",
        entity_id=user.id,
    )
    db.commit()
    dispatch_email_best_effort(
        recipient_email=user.email,
        subject="HotelX Pro Password Reset",
        body=f"Use this reset token within {settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes: {raw_token}",
    )
    return raw_token if not settings.is_production else None


def reset_password(db: Session, raw_token: str, new_password: str) -> None:
    now = utc_now_naive()
    reset_rec = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(raw_token))
    )
    if not reset_rec or reset_rec.used or reset_rec.expires_at < now:
        raise UnauthorizedError("Invalid or expired password reset token")

    user = get_user_by_id(db, reset_rec.user_id)
    if not user:
        raise UnauthorizedError("User not found")

    user.password_hash = hash_password(new_password)
    reset_rec.used = True
    reset_rec.used_at = now

    # Revoke all active refresh tokens upon password reset
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    record_audit_log(
        db,
        user_id=user.id,
        action="auth.reset_password",
        entity_type="user",
        entity_id=user.id,
    )
    db.commit()
