from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.permissions import PERMISSIONS_CATALOG, ROLE_PERMISSIONS_MAP
import app.models  # noqa: F401
from app.models.permission import Permission
from app.models.role import Role


def seed_roles_and_permissions(db: Session) -> dict[str, Role]:
    """Idempotently seed all permissions and the 8 system roles."""
    perm_by_code: dict[str, Permission] = {
        p.code: p for p in db.scalars(select(Permission)).all()
    }
    for code, desc in PERMISSIONS_CATALOG:
        if code not in perm_by_code:
            perm = Permission(code=code, description=desc)
            db.add(perm)
            perm_by_code[code] = perm
    db.flush()

    roles_by_name: dict[str, Role] = {
        r.name: r for r in db.scalars(select(Role)).all()
    }
    for role_name, perm_codes in ROLE_PERMISSIONS_MAP.items():
        role = roles_by_name.get(role_name)
        if not role:
            role = Role(
                name=role_name,
                description=f"System role: {role_name.replace('_', ' ').title()}",
            )
            db.add(role)
            db.flush()
            roles_by_name[role_name] = role
        role.permissions = [perm_by_code[c] for c in perm_codes if c in perm_by_code]

    db.commit()
    return roles_by_name


def main() -> None:
    db = SessionLocal()
    try:
        roles = seed_roles_and_permissions(db)
        print(f"Seeded {len(PERMISSIONS_CATALOG)} permissions and {len(roles)} roles.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
