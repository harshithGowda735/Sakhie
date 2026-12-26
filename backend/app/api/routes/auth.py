"""Stage 7 authentication routes: register, login, refresh, logout, and me."""

from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy.orm import Session

from app.api.deps import require_authenticated_user
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.security import decode_access_token, rate_limiter
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth_pairing import (
    AuthTokenResponse,
    AuthUserResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
)
from app.services.auth_service import (
    login_user,
    refresh_user_session,
    register_user,
    revoke_session,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _check_rate_limit(request: Request, bucket: str, settings: Settings) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"{bucket}:{client_ip}"
    if not rate_limiter.allow(
        key,
        max_attempts=settings.auth_rate_limit_max_attempts,
        window_seconds=settings.auth_rate_limit_window_seconds,
    ):
        raise AppError(
            code="rate_limited",
            message="Too many attempts. Please wait a moment and try again.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    _check_rate_limit(request, "register", settings)
    return register_user(
        db=db,
        settings=settings,
        name=payload.name,
        email=payload.email,
        password=payload.password,
        role=payload.role,
        preferred_language=payload.preferred_language,
    )


@router.post("/login", response_model=AuthTokenResponse)
def post_login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    _check_rate_limit(request, "login", settings)
    return login_user(
        db=db,
        settings=settings,
        email=payload.email,
        password=payload.password,
    )


@router.post("/refresh", response_model=AuthTokenResponse)
def post_refresh(
    payload: RefreshRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    _check_rate_limit(request, "refresh", settings)
    return refresh_user_session(
        db=db,
        settings=settings,
        refresh_token=payload.refresh_token,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def post_logout(
    payload: LogoutRequest | None = None,
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    session_id: str | None = None
    if authorization and authorization.lower().startswith("bearer "):
        decoded = decode_access_token(
            authorization.split(" ", 1)[1].strip(), settings.auth_jwt_secret
        )
        if decoded:
            session_id = str(decoded["sid"])
    revoke_session(
        db=db,
        session_id=session_id,
        refresh_token=payload.refresh_token if payload else None,
    )


@router.get("/me", response_model=AuthUserResponse)
def get_me(user: User = Depends(require_authenticated_user)) -> AuthUserResponse:
    return AuthUserResponse.model_validate(user)
