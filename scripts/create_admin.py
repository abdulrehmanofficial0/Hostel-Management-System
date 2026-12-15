import argparse

from sqlalchemy import select

from app.core.constants import RoleName
from app.core.database import SessionLocal
from app.core.security import hash_password
import app.models  # noqa: F401
from app.models.role import Role
from app.models.user import User
from scripts.seed_roles_permissions import seed_roles_and_permissions


def create_super_admin(full_name: str, email: str, password: str) -> User:
    db = SessionLocal()
    try:
        seed_roles_and_permissions(db)
        email_norm = email.strip().lower()
        existing = db.scalar(select(User).where(User.email == email_norm))
        if existing:
            print(f"Admin user {email_norm} already exists (id={existing.id}).")
            return existing

        admin_role = db.scalar(select(Role).where(Role.name == RoleName.SUPER_ADMIN.value))
        user = User(
            full_name=full_name.strip(),
            email=email_norm,
            password_hash=hash_password(password),
            is_active=True,
        )
        if admin_role:
            user.roles.append(admin_role)
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"Created Super Admin: {user.email} (id={user.id})")
        return user
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create initial Super Admin account")
    parser.add_argument("--name", default="HotelX Super Admin")
    parser.add_argument("--email", default="admin@hotelxpro.local")
    parser.add_argument("--password", default="Admin@12345")
    args = parser.parse_args()
    create_super_admin(args.name, args.email, args.password)
