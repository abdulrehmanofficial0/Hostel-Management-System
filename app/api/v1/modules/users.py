from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permissions
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.user_repository import get_user_by_id, list_users
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.services import user_service


router = APIRouter()


@router.get("", response_model=List[UserOut])
def list_all_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("user.view")),
) -> List[UserOut]:
    return [UserOut.model_validate(u) for u in list_users(db, skip=skip, limit=limit, search=search)]


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("user.create")),
) -> UserOut:
    return UserOut.model_validate(user_service.create_user(db, payload, actor_id=actor.id))


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("user.view")),
) -> UserOut:
    user = get_user_by_id(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    return UserOut.model_validate(user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permissions("user.update")),
) -> UserOut:
    return UserOut.model_validate(user_service.update_user(db, user_id, payload, actor_id=actor.id))
