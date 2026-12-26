"""Stage 7 QR family pairing and mother-controlled consent management routes."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import require_authenticated_user
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.security import rate_limiter
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth_pairing import (
    AuthTokenResponse,
    ConsentResponse,
    ConsentUpdateRequest,
    InvitationCreateRequest,
    InvitationCreateResponse,
    InvitationListResponse,
    InvitationOnboardRequest,
    InvitationRespondRequest,
    InvitationRespondResponse,
    InvitationSummaryResponse,
    InvitationValidateRequest,
    InvitationValidateResponse,
    PairedRelationshipListResponse,
    PairedRelationshipResponse,
)
from app.services.pairing_service import (
    cancel_invitation,
    create_qr_invitation,
    get_relationship_consent,
    list_paired_relationships,
    list_son_invitations,
    onboard_mother_with_invitation,
    preview_invitation_public,
    respond_to_invitation,
    revoke_relationship,
    update_relationship_consent,
    validate_invitation_for_mother,
)

router = APIRouter(prefix="/pairing", tags=["pairing"])


@router.post(
    "/invitations",
    response_model=InvitationCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_create_invitation(
    payload: InvitationCreateRequest,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InvitationCreateResponse:
    return create_qr_invitation(
        db=db,
        settings=settings,
        creator_user_id=user.id,
        relationship_label=payload.relationship_label,
    )


@router.get("/invitations", response_model=InvitationListResponse)
def get_my_invitations(
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> InvitationListResponse:
    return InvitationListResponse(
        items=list_son_invitations(db=db, creator_user_id=user.id)
    )


@router.post(
    "/invitations/{invitation_id}/cancel",
    response_model=InvitationSummaryResponse,
)
def post_cancel_invitation(
    invitation_id: str,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> InvitationSummaryResponse:
    return cancel_invitation(
        db=db, invitation_id=invitation_id, creator_user_id=user.id
    )


@router.post("/invitations/preview", response_model=InvitationValidateResponse)
def post_preview_invitation(
    payload: InvitationValidateRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InvitationValidateResponse:
    """Unauthenticated preview for passwordless mother QR/code onboarding."""
    client_ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(
        f"inv_preview:{client_ip}",
        max_attempts=settings.auth_rate_limit_max_attempts,
        window_seconds=settings.auth_rate_limit_window_seconds,
    ):
        raise AppError(
            code="rate_limited",
            message="Too many attempts. Please wait a moment and try again.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    return preview_invitation_public(
        db=db,
        token_or_payload=payload.token_or_payload,
    )


@router.post(
    "/onboard",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_onboard_mother(
    payload: InvitationOnboardRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    """Passwordless mother onboarding: atomically consume invitation and issue JWT."""
    client_ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(
        f"inv_onboard:{client_ip}",
        max_attempts=settings.auth_rate_limit_max_attempts,
        window_seconds=settings.auth_rate_limit_window_seconds,
    ):
        raise AppError(
            code="rate_limited",
            message="Too many attempts. Please wait a moment and try again.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    return onboard_mother_with_invitation(
        db=db,
        settings=settings,
        token_or_payload=payload.token_or_payload,
        mother_name=payload.mother_name,
        preferred_language=payload.preferred_language,
        permissions=payload.permissions,
    )


@router.post("/invitations/validate", response_model=InvitationValidateResponse)
def post_validate_invitation(
    payload: InvitationValidateRequest,
    request: Request,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InvitationValidateResponse:
    client_ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(
        f"inv_validate:{client_ip}",
        max_attempts=settings.auth_rate_limit_max_attempts,
        window_seconds=settings.auth_rate_limit_window_seconds,
    ):
        raise AppError(
            code="rate_limited",
            message="Too many attempts. Please wait a moment and try again.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    return validate_invitation_for_mother(
        db=db,
        token_or_payload=payload.token_or_payload,
        mother_user_id=user.id,
    )


@router.post("/invitations/respond", response_model=InvitationRespondResponse)
def post_respond_invitation(
    payload: InvitationRespondRequest,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> InvitationRespondResponse:
    return respond_to_invitation(
        db=db,
        token_or_payload=payload.token_or_payload,
        mother_user_id=user.id,
        decision=payload.decision,
        permissions=payload.permissions,
    )


@router.get("/relationships", response_model=PairedRelationshipListResponse)
def get_paired_relationships(
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PairedRelationshipListResponse:
    return PairedRelationshipListResponse(
        items=list_paired_relationships(db=db, user_id=user.id)
    )


@router.get(
    "/relationships/{relationship_id}/consent",
    response_model=ConsentResponse,
)
def get_consent(
    relationship_id: str,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> ConsentResponse:
    return get_relationship_consent(
        db=db, relationship_id=relationship_id, user_id=user.id
    )


@router.patch(
    "/relationships/{relationship_id}/consent",
    response_model=ConsentResponse,
)
def patch_consent(
    relationship_id: str,
    payload: ConsentUpdateRequest,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> ConsentResponse:
    return update_relationship_consent(
        db=db,
        relationship_id=relationship_id,
        user_id=user.id,
        payload=payload,
    )


@router.post(
    "/relationships/{relationship_id}/revoke",
    response_model=PairedRelationshipResponse,
)
def post_revoke_relationship(
    relationship_id: str,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> PairedRelationshipResponse:
    return revoke_relationship(
        db=db, relationship_id=relationship_id, user_id=user.id
    )
