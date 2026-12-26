"""Service layer for Stage 7 user registration, login, session rotation, and revocation."""

from datetime import datetime, timedelta, timezone

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.models import AuthSession, User
from app.schemas.auth_pairing import AuthTokenResponse, AuthUserResponse


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _normalize_email(email: str) -> str:
    cleaned = email.strip().lower()
    if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
        raise AppError(
            code="invalid_email",
            message="Please enter a valid email address.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return cleaned


def _as_aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _issue_session_tokens(
    db: Session,
    user: User,
    settings: Settings,
) -> AuthTokenResponse:
    now = _utcnow()
    raw_refresh = generate_opaque_token(48)
    refresh_hash = hash_token(raw_refresh)
    refresh_expires = now + timedelta(days=settings.auth_refresh_token_ttl_days)

    session = AuthSession(
        user_id=user.id,
        refresh_token_hash=refresh_hash,
        expires_at=refresh_expires,
        last_used_at=now,
        created_at=now,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    access_token, access_expires = create_access_token(
        user_id=user.id,
        role=user.role,
        session_id=session.id,
        secret=settings.auth_jwt_secret,
        ttl_minutes=settings.auth_access_token_ttl_minutes,
    )
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_at=access_expires,
        user=AuthUserResponse.model_validate(user),
    )


def register_user(
    db: Session,
    settings: Settings,
    *,
    name: str,
    email: str,
    password: str,
    role: str,
    preferred_language: str,
) -> AuthTokenResponse:
    norm_email = _normalize_email(email)
    existing = db.scalar(select(User).where(User.email == norm_email))
    if existing is not None:
        # Generic conflict message to minimize account enumeration.
        raise AppError(
            code="registration_failed",
            message="Unable to create account with the provided details.",
            status_code=status.HTTP_409_CONFLICT,
        )

    user = User(
        name=name.strip(),
        email=norm_email,
        password_hash=hash_password(password),
        email_verified=False,
        role=role,
        preferred_language=preferred_language.strip() or "kn-IN",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _issue_session_tokens(db, user, settings)


def login_user(
    db: Session,
    settings: Settings,
    *,
    email: str,
    password: str,
) -> AuthTokenResponse:
    norm_email = _normalize_email(email)
    user = db.scalar(select(User).where(User.email == norm_email))
    if user is None or not verify_password(password, user.password_hash):
        # Always return generic message to avoid leaking whether the account exists.
        raise AppError(
            code="invalid_credentials",
            message="Invalid email or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return _issue_session_tokens(db, user, settings)


def refresh_user_session(
    db: Session,
    settings: Settings,
    *,
    refresh_token: str,
) -> AuthTokenResponse:
    token_hash = hash_token(refresh_token.strip())
    session = db.scalar(
        select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
    )
    now = _utcnow()
    if (
        session is None
        or session.revoked_at is not None
        or _as_aware(session.expires_at) <= now
    ):
        raise AppError(
            code="invalid_refresh_token",
            message="Session has expired or been revoked. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    user = db.get(User, session.user_id)
    if user is None:
        raise AppError(
            code="invalid_refresh_token",
            message="Session is no longer valid. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Rotate refresh token atomically (single-use refresh token).
    new_raw_refresh = generate_opaque_token(48)
    session.refresh_token_hash = hash_token(new_raw_refresh)
    session.last_used_at = now
    session.expires_at = now + timedelta(days=settings.auth_refresh_token_ttl_days)
    db.commit()

    access_token, access_expires = create_access_token(
        user_id=user.id,
        role=user.role,
        session_id=session.id,
        secret=settings.auth_jwt_secret,
        ttl_minutes=settings.auth_access_token_ttl_minutes,
    )
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=new_raw_refresh,
        expires_at=access_expires,
        user=AuthUserResponse.model_validate(user),
    )


def revoke_session(
    db: Session,
    *,
    session_id: str | None = None,
    refresh_token: str | None = None,
) -> None:
    now = _utcnow()
    session: AuthSession | None = None
    if session_id:
        session = db.get(AuthSession, session_id)
    elif refresh_token:
        session = db.scalar(
            select(AuthSession).where(
                AuthSession.refresh_token_hash == hash_token(refresh_token.strip())
            )
        )
    if session is not None and session.revoked_at is None:
        session.revoked_at = now
        db.commit()
