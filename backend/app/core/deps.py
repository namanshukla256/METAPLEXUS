from __future__ import annotations

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import decode_token
from app.db.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise ApiError(status_code=401, code="not_authenticated", message="Authentication required.")
    try:
        payload = decode_token(credentials.credentials)
    except Exception:
        raise ApiError(status_code=401, code="invalid_token", message="Token is invalid or expired.")
    if payload.get("type") != "access":
        raise ApiError(status_code=401, code="invalid_token", message="Not an access token.")
    user_id = int(payload["sub"])
    user = session.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise ApiError(status_code=401, code="user_not_found", message="User account not found or inactive.")
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_db),
) -> User | None:
    if credentials is None:
        return None
    try:
        return get_current_user(credentials, session)
    except ApiError:
        return None
