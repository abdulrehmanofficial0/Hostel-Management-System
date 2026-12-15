import time
from collections import defaultdict, deque
from threading import Lock
from typing import Callable

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import RateLimitError, UnauthorizedError
from app.core.security import JWTError, decode_token
from app.dependencies.database import get_db
from app.models.user import User
from app.repositories.user_repository import get_user_by_id


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/auth/login",
    auto_error=False,
)

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_lock = Lock()


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate current user from Bearer access JWT."""
    if not token:
        raise UnauthorizedError("Missing authentication token")
    try:
        payload = decode_token(token)
    except JWTError as exc:
        raise UnauthorizedError("Invalid or expired authentication token") from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Invalid token type")

    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise UnauthorizedError("Malformed token subject") from exc

    user = get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("User account is inactive or does not exist")
    return user


def get_optional_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated user if Bearer token is provided, otherwise None."""
    if not token:
        return None
    return get_current_user(token=token, db=db)


def rate_limit(
    scope: str,
    max_attempts: int | None = None,
    window_seconds: int | None = None,
) -> Callable[[Request], None]:
    """Simple sliding-window IP rate limiter for sensitive endpoints."""
    limit = max_attempts or settings.RATE_LIMIT_LOGIN_MAX_ATTEMPTS
    window = window_seconds or settings.RATE_LIMIT_WINDOW_SECONDS

    def _checker(request: Request) -> None:
        client_host = request.client.host if request.client else "unknown"
        key = f"{scope}:{client_host}"
        now = time.monotonic()
        with _rate_lock:
            bucket = _rate_buckets[key]
            cutoff = now - window
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                raise RateLimitError()
            bucket.append(now)

    return _checker
