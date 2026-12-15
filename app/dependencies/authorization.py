from typing import Callable

from fastapi import Depends

from app.core.constants import RoleName
from app.core.exceptions import ForbiddenError
from app.dependencies.authentication import get_current_user
from app.models.user import User


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Dependency enforcing that the user has at least one of the allowed roles."""
    allowed_set = set(allowed_roles)

    def _guard(current_user: User = Depends(get_current_user)) -> User:
        user_roles = set(current_user.role_names)
        if RoleName.SUPER_ADMIN.value in user_roles:
            return current_user
        if not (user_roles & allowed_set):
            raise ForbiddenError("Your role is not authorized for this resource")
        return current_user

    return _guard


def require_permissions(*required_codes: str) -> Callable[[User], User]:
    """Dependency enforcing granular RBAC permission codes."""
    needed = set(required_codes)

    def _guard(current_user: User = Depends(get_current_user)) -> User:
        if RoleName.SUPER_ADMIN.value in current_user.role_names:
            return current_user
        user_perms = set(current_user.permission_codes)
        missing = needed - user_perms
        if missing:
            raise ForbiddenError(
                f"Missing required permission(s): {', '.join(sorted(missing))}"
            )
        return current_user

    return _guard
