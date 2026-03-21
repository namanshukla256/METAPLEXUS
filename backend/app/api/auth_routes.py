from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.errors import ApiError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.models import User
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

auth_router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@auth_router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: RegisterRequest, session: Session = Depends(get_db)) -> TokenResponse:
    existing = session.execute(select(User).where(User.email == body.email.lower().strip())).scalar_one_or_none()
    if existing is not None:
        raise ApiError(status_code=409, code="email_exists", message="An account with this email already exists.")
    user = User(
        name=body.name.strip(),
        email=body.email.lower().strip(),
        organization=body.organization.strip(),
        phone=body.phone.strip(),
        password_hash=hash_password(body.password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        user=UserResponse.model_validate(user),
    )


@auth_router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, session: Session = Depends(get_db)) -> TokenResponse:
    user = session.execute(
        select(User).where(User.email == body.email.lower().strip())
    ).scalar_one_or_none()
    if user is None or not verify_password(body.password, user.password_hash):
        raise ApiError(status_code=401, code="invalid_credentials", message="Invalid email or password.")
    if not user.is_active:
        raise ApiError(status_code=403, code="account_disabled", message="Account is disabled.")
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        user=UserResponse.model_validate(user),
    )


@auth_router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, session: Session = Depends(get_db)) -> TokenResponse:
    try:
        payload = decode_token(body.refresh_token)
    except Exception:
        raise ApiError(status_code=401, code="invalid_token", message="Refresh token is invalid or expired.")
    if payload.get("type") != "refresh":
        raise ApiError(status_code=401, code="invalid_token", message="Not a refresh token.")
    user_id = int(payload["sub"])
    user = session.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise ApiError(status_code=401, code="user_not_found", message="User not found.")
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        user=UserResponse.model_validate(user),
    )


@auth_router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)
