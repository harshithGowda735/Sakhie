"""Shared API dependencies (including development-only user identity boundary).

IMPORTANT: Reading `X-User-Id` is a TEMPORARY development-only identity
mechanism because full user authentication is not implemented yet. It must NOT
be treated as secure production authentication.
"""

from fastapi import Header, status

from app.core.exceptions import AppError


def require_dev_user_id(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> str:
    """Require a non-empty `X-User-Id` header for user-scoped dev APIs."""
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
    return cleaned


def optional_dev_user_id(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> str | None:
    """Return `X-User-Id` when supplied, otherwise None."""
    cleaned = (x_user_id or "").strip()
    return cleaned or None
