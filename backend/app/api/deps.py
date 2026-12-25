"""Shared API dependencies (including development-only user identity boundary).

IMPORTANT: Reading `X-User-Id` is a TEMPORARY development-only identity
mechanism because full user authentication is not implemented yet. It must NOT
be treated as secure production authentication.

- In `development`/`test` mode: auto-provisions the user row safely using a
  concurrent-safe savepoint so PostgreSQL foreign keys are always respected.
- In `production` mode: never auto-creates arbitrary users; returns HTTP 401
  if the user does not exist.
"""

from fastapi import Depends, Header, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.db.models import User
from app.db.session import get_db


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
        # Concurrent request provisioned the same user_id first; fetch it cleanly.
        db.rollback()
        existing = db.get(User, user_id)
        if existing is not None:
            return existing
        raise


def require_dev_user_id(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> str:
    """Require a non-empty `X-User-Id` header and ensure a valid DB user row."""
    cleaned = (x_user_id or "").strip()
    if not cleaned:
        raise AppError(
            code="missing_user_identity",
            message=(
                "X-User-Id header is required for user-scoped endpoints "
                "(temporary development-only identity; not production auth)."
            ),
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
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> str | None:
    """Return validated `X-User-Id` when supplied, otherwise None."""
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
