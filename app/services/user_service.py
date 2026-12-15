from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import RoleName
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.core.security import hash_password
from app.models.guest import Guest
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.repositories.user_repository import get_user_by_email, get_user_by_id
from app.schemas.user import PermissionCreate, RoleCreate, RoleUpdate, UserCreate, UserUpdate
from app.services.audit_service import record_audit_log
from app.utils.validators import validate_phone


def create_user(
    db: Session,
    payload: UserCreate,
    actor_id: Optional[int] = None,
) -> User:
    email_norm = payload.email.strip().lower()
    if get_user_by_email(db, email_norm):
        raise ConflictError("User with this email already exists")

    roles = list(db.scalars(select(Role).where(Role.name.in_(payload.role_names))).all())
    if len(roles) != len(set(payload.role_names)):
        raise ValidationDomainError("One or more requested roles do not exist")

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        phone=validate_phone(payload.phone),
        password_hash=hash_password(payload.password),
        is_active=payload.is_active,
    )
    user.roles = roles
    db.add(user)
    db.flush()

    if any(role.name == RoleName.CUSTOMER.value for role in roles):
        parts = user.full_name.split()
        db.add(
            Guest(
                user_id=user.id,
                first_name=parts[0] if parts else "Guest",
                last_name=" ".join(parts[1:]) if len(parts) > 1 else "-",
                email=user.email,
                phone=user.phone or "N/A",
            )
        )

    record_audit_log(
        db,
        user_id=actor_id,
        action="user.created",
        entity_type="user",
        entity_id=user.id,
        after_data={"email": user.email, "roles": [r.name for r in roles]},
    )
    db.commit()
    return get_user_by_id(db, user.id) or user


def update_user(
    db: Session,
    user_id: int,
    payload: UserUpdate,
    actor_id: Optional[int] = None,
) -> User:
    user = get_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    before = {"full_name": user.full_name, "phone": user.phone, "is_active": user.is_active}

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = validate_phone(payload.phone)
    if payload.is_active is not None:
        user.is_active = payload.is_active

    record_audit_log(
        db,
        user_id=actor_id,
        action="user.updated",
        entity_type="user",
        entity_id=user.id,
        before_data=before,
        after_data={
            "full_name": user.full_name,
            "phone": user.phone,
            "is_active": user.is_active,
        },
    )
    db.commit()
    return get_user_by_id(db, user.id) or user


def assign_user_roles(
    db: Session,
    user_id: int,
    role_names: list[str],
    actor_id: Optional[int] = None,
) -> User:
    user = get_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User not found")

    roles = list(db.scalars(select(Role).where(Role.name.in_(role_names))).all())
    if len(roles) != len(set(role_names)):
        raise ValidationDomainError("One or more role names are invalid")

    before_roles = user.role_names
    user.roles = roles
    record_audit_log(
        db,
        user_id=actor_id,
        action="user.roles_assigned",
        entity_type="user",
        entity_id=user.id,
        before_data={"roles": before_roles},
        after_data={"roles": [r.name for r in roles]},
    )
    db.commit()
    return get_user_by_id(db, user.id) or user


def list_roles(db: Session) -> list[Role]:
    stmt = select(Role).options(selectinload(Role.permissions)).order_by(Role.id)
    return list(db.scalars(stmt).all())


def create_role(db: Session, payload: RoleCreate, actor_id: Optional[int] = None) -> Role:
    if db.scalar(select(Role).where(Role.name == payload.name.strip())):
        raise ConflictError("Role already exists")
    perms = (
        list(db.scalars(select(Permission).where(Permission.code.in_(payload.permission_codes))).all())
        if payload.permission_codes
        else []
    )
    role = Role(name=payload.name.strip(), description=payload.description)
    role.permissions = perms
    db.add(role)
    db.flush()
    record_audit_log(
        db,
        user_id=actor_id,
        action="role.created",
        entity_type="role",
        entity_id=role.id,
        after_data={"name": role.name, "permissions": [p.code for p in perms]},
    )
    db.commit()
    db.refresh(role)
    return role


def update_role(db: Session, role_id: int, payload: RoleUpdate, actor_id: Optional[int] = None) -> Role:
    role = db.scalar(
        select(Role).options(selectinload(Role.permissions)).where(Role.id == role_id)
    )
    if not role:
        raise NotFoundError("Role not found")
    before = {"permissions": [p.code for p in role.permissions]}
    if payload.description is not None:
        role.description = payload.description
    if payload.permission_codes is not None:
        perms = list(
            db.scalars(select(Permission).where(Permission.code.in_(payload.permission_codes))).all()
        )
        role.permissions = perms
    record_audit_log(
        db,
        user_id=actor_id,
        action="role.updated",
        entity_type="role",
        entity_id=role.id,
        before_data=before,
        after_data={"permissions": [p.code for p in role.permissions]},
    )
    db.commit()
    db.refresh(role)
    return role


def list_permissions(db: Session) -> list[Permission]:
    return list(db.scalars(select(Permission).order_by(Permission.code)).all())


def create_permission(db: Session, payload: PermissionCreate) -> Permission:
    code = payload.code.strip()
    if db.scalar(select(Permission).where(Permission.code == code)):
        raise ConflictError("Permission code already exists")
    perm = Permission(code=code, description=payload.description)
    db.add(perm)
    db.commit()
    db.refresh(perm)
    return perm
