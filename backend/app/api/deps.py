"""Shared API dependencies (Stage 7 JWT auth with dev-only X-User-Id isolation).

Authentication precedence:
1. ``Authorization: Bearer <access_token>`` (verified HS256 JWT + active AuthSession).
2. ``X-User-Id`` header ONLY when ``ALLOW_DEV_USER_HEADER=true`` AND
   ``APP_ENV != "production"`` (strictly rejected in production).
"""

from datetime import datetime, timezone

from fastapi import Depends, Header, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.db.models import AuthSession, User
from app.db.session import get_db


def _as_aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _resolve_bearer_user_id(
    authorization: str | None,
    db: Session,
    settings: Settings,
) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AppError(
            code="invalid_authorization_header",
            message="Authorization header must use Bearer token format.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    payload = decode_access_token(parts[1].strip(), settings.auth_jwt_secret)
    if payload is None:
        raise AppError(
            code="invalid_access_token",
            message="Access token is invalid or expired.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    session_id = str(payload["sid"])
    user_id = str(payload["sub"])
    auth_session = db.get(AuthSession, session_id)
    if (
        auth_session is None
        or auth_session.user_id != user_id
        or auth_session.revoked_at is not None
        or _as_aware(auth_session.expires_at) <= datetime.now(timezone.utc)
    ):
        raise AppError(
            code="session_revoked",
            message="Your session has expired or been signed out. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    user = db.get(User, user_id)
    if user is None:
        raise AppError(
            code="invalid_access_token",
            message="Account no longer exists.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return user.id


def ensure_user_exists(
    db: Session,
    user_id: str,
    settings: Settings,
) -> User:
    """Return an existing user, auto-provision in dev/test, or reject with 401 in prod."""
    existing = db.get(User, user_id)
    if existing is not None:
        return existing

    if settings.app_env == "production":
        raise AppError(
            code="user_not_provisioned",
            message="User identity is not provisioned.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        with db.begin_nested():
            user = User(
                id=user_id,
                name=f"Dev User ({user_id[:16]})",
                role="elderly",
                preferred_language="kn-IN",
            )
            db.add(user)
            db.flush()
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        existing = db.get(User, user_id)
        if existing is not None:
            return existing
        raise


def require_authenticated_user(
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    """Require a verified Bearer JWT access token (NEVER accepts X-User-Id)."""
    user_id = _resolve_bearer_user_id(authorization, db, settings)
    if not user_id:
        raise AppError(
            code="authentication_required",
            message="Please sign in to access this resource.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    user = db.get(User, user_id)
    if user is None:
        raise AppError(
            code="authentication_required",
            message="Please sign in to access this resource.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return user


def require_dev_user_id(
    authorization: str | None = Header(default=None, alias="Authorization"),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> str:
    """Resolve authenticated Bearer user first; fallback to X-User-Id only in dev/test."""
    bearer_user_id = _resolve_bearer_user_id(authorization, db, settings)
    if bearer_user_id is not None:
        return bearer_user_id

    if not settings.dev_user_header_enabled:
        raise AppError(
            code="authentication_required",
            message="Bearer authentication is required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    cleaned = (x_user_id or "").strip()
    if not cleaned:
        raise AppError(
            code="missing_user_identity",
            message="Authentication token or development X-User-Id header is required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    if len(cleaned) > 36:
        raise AppError(
            code="invalid_user_identity",
            message="X-User-Id must be 36 characters or fewer.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    ensure_user_exists(db=db, user_id=cleaned, settings=settings)
    return cleaned


def optional_dev_user_id(
    authorization: str | None = Header(default=None, alias="Authorization"),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> str | None:
    """Return Bearer user ID when supplied, else dev X-User-Id (when enabled), else None."""
    bearer_user_id = _resolve_bearer_user_id(authorization, db, settings)
    if bearer_user_id is not None:
        return bearer_user_id

    if not settings.dev_user_header_enabled:
        return None

    cleaned = (x_user_id or "").strip()
    if not cleaned:
        return None
    if len(cleaned) > 36:
        raise AppError(
            code="invalid_user_identity",
            message="X-User-Id must be 36 characters or fewer.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    ensure_user_exists(db=db, user_id=cleaned, settings=settings)
    return cleaned
