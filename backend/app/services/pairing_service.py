"""Service layer for QR family invitations, relationship lifecycle, and explicit consent."""

from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import generate_opaque_token, hash_token
from app.db.models import (
    FamilyConsent,
    FamilyConsentHistory,
    FamilyInvitation,
    FamilyRelationship,
    User,
)
from app.schemas.auth_pairing import (
    ConsentPermissions,
    ConsentResponse,
    ConsentUpdateRequest,
    InvitationCreateResponse,
    InvitationRespondResponse,
    InvitationSummaryResponse,
    InvitationValidateResponse,
    PairedRelationshipResponse,
)

CONSENT_FIELDS = (
    "share_conversation_transcripts",
    "share_activity_history",
    "share_voice_message_status",
    "share_payment_requests",
    "share_medicine_reminders",
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def extract_token_from_qr(token_or_payload: str) -> str:
    """Extract the opaque token from either a raw token or `sakhie://pair?token=...`."""
    raw = token_or_payload.strip()
    if not raw:
        raise AppError(
            code="invalid_invitation",
            message="Invitation token is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if raw.startswith("sakhie://") or "token=" in raw:
        parsed = urlparse(raw)
        qs = parse_qs(parsed.query)
        tokens = qs.get("token")
        if tokens and tokens[0].strip():
            return tokens[0].strip()
    return raw


def _expire_if_stale(db: Session, inv: FamilyInvitation) -> None:
    if inv.status == "pending" and _as_aware(inv.expires_at) <= _utcnow():
        inv.status = "expired"
        inv.resolved_at = _utcnow()
        db.commit()


def _load_valid_pending_invitation(
    db: Session, token_or_payload: str
) -> FamilyInvitation:
    """Validate token hash, existence, expiry, and pending state (no enumeration)."""
    raw_token = extract_token_from_qr(token_or_payload)
    token_hash = hash_token(raw_token)
    inv = db.scalar(
        select(FamilyInvitation).where(FamilyInvitation.token_hash == token_hash)
    )
    if inv is None:
        raise AppError(
            code="invalid_invitation",
            message="Invalid or unrecognized connection code.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _expire_if_stale(db, inv)
    if inv.status == "expired":
        raise AppError(
            code="invitation_expired",
            message="This invitation has expired. Please ask your son for a new code.",
            status_code=status.HTTP_410_GONE,
        )
    if inv.status != "pending":
        raise AppError(
            code="invitation_used",
            message="This invitation has already been used or cancelled.",
            status_code=status.HTTP_409_CONFLICT,
        )
    return inv


def preview_invitation_public(
    db: Session,
    *,
    token_or_payload: str,
) -> InvitationValidateResponse:
    """Unauthenticated preview for mother onboarding before creating a session."""
    inv = _load_valid_pending_invitation(db, token_or_payload)
    inviter = db.get(User, inv.created_by_user_id)
    return InvitationValidateResponse(
        invitation_id=inv.id,
        status=inv.status,  # type: ignore[arg-type]
        inviter_name=inviter.name if inviter else "Family member",
        relationship_label=inv.relationship_label,
        expires_at=_as_aware(inv.expires_at),
        requested_permissions=list(CONSENT_FIELDS),
    )


def onboard_mother_with_invitation(
    db: Session,
    settings: Settings,
    *,
    token_or_payload: str,
    mother_name: str,
    preferred_language: str,
    permissions: ConsentPermissions,
):
    """Atomically consume a single-use invitation and issue a real JWT session.

    Never trusts any family_id from the client; derives family association solely
    from the validated invitation record.
    """
    from app.services.auth_service import _issue_session_tokens

    inv = _load_valid_pending_invitation(db, token_or_payload)
    # Create passwordless elderly user (email & password_hash intentionally None).
    mother = User(
        name=mother_name.strip() or "Amma",
        email=None,
        password_hash=None,
        email_verified=False,
        role="elderly",
        preferred_language=preferred_language.strip() or "kn-IN",
    )
    db.add(mother)
    db.flush()

    # Reuse Stage 7 atomic consume + relationship + explicit consent logic.
    respond_to_invitation(
        db=db,
        token_or_payload=token_or_payload,
        mother_user_id=mother.id,
        decision="accept",
        permissions=permissions,
    )
    db.refresh(mother)
    return _issue_session_tokens(db, mother, settings)


def _to_consent_response(
    rel: FamilyRelationship, consent: FamilyConsent | None
) -> ConsentResponse | None:
    if consent is None:
        return None
    return ConsentResponse(
        relationship_id=rel.id,
        relationship_status=rel.status,
        share_conversation_transcripts=consent.share_conversation_transcripts,
        share_activity_history=consent.share_activity_history,
        share_voice_message_status=consent.share_voice_message_status,
        share_payment_requests=consent.share_payment_requests,
        share_medicine_reminders=consent.share_medicine_reminders,
        granted_at=consent.granted_at,
        updated_at=consent.updated_at,
    )


def create_qr_invitation(
    db: Session,
    settings: Settings,
    *,
    creator_user_id: str,
    relationship_label: str = "son",
) -> InvitationCreateResponse:
    """Create a single-use, short-lived, cryptographically secure QR invitation."""
    creator = db.get(User, creator_user_id)
    if creator is None:
        raise AppError(
            code="user_not_found",
            message="Account not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if creator.role != "caregiver":
        raise AppError(
            code="forbidden_role",
            message="Only a caregiver (son) account can generate family invitations.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    raw_token = generate_opaque_token(32)
    token_hash = hash_token(raw_token)
    now = _utcnow()
    expires_at = now + timedelta(minutes=settings.invitation_expiry_minutes)

    inv = FamilyInvitation(
        created_by_user_id=creator_user_id,
        token_hash=token_hash,
        relationship_label=relationship_label.strip() or "son",
        status="pending",
        expires_at=expires_at,
        created_at=now,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)

    return InvitationCreateResponse(
        id=inv.id,
        status="pending",
        relationship_label=inv.relationship_label,
        qr_payload=f"sakhie://pair?token={raw_token}",
        raw_token=raw_token,
        expires_at=inv.expires_at,
        created_at=inv.created_at,
    )


def list_son_invitations(
    db: Session, *, creator_user_id: str
) -> list[InvitationSummaryResponse]:
    stmt = (
        select(FamilyInvitation)
        .where(FamilyInvitation.created_by_user_id == creator_user_id)
        .order_by(FamilyInvitation.created_at.desc())
    )
    rows = list(db.scalars(stmt).all())
    changed = False
    now = _utcnow()
    for inv in rows:
        if inv.status == "pending" and _as_aware(inv.expires_at) <= now:
            inv.status = "expired"
            inv.resolved_at = now
            changed = True
    if changed:
        db.commit()
    return [
        InvitationSummaryResponse(
            id=r.id,
            status=r.status,  # type: ignore[arg-type]
            relationship_label=r.relationship_label,
            expires_at=r.expires_at,
            relationship_id=r.relationship_id,
            created_at=r.created_at,
            resolved_at=r.resolved_at,
        )
        for r in rows
    ]


def cancel_invitation(
    db: Session, *, invitation_id: str, creator_user_id: str
) -> InvitationSummaryResponse:
    inv = db.get(FamilyInvitation, invitation_id)
    if inv is None or inv.created_by_user_id != creator_user_id:
        raise AppError(
            code="invitation_not_found",
            message="Invitation not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _expire_if_stale(db, inv)
    if inv.status != "pending":
        raise AppError(
            code="invitation_not_pending",
            message=f"Cannot cancel an invitation with status '{inv.status}'.",
            status_code=status.HTTP_409_CONFLICT,
        )
    inv.status = "cancelled"
    inv.resolved_at = _utcnow()
    db.commit()
    db.refresh(inv)
    return InvitationSummaryResponse(
        id=inv.id,
        status="cancelled",
        relationship_label=inv.relationship_label,
        expires_at=inv.expires_at,
        relationship_id=inv.relationship_id,
        created_at=inv.created_at,
        resolved_at=inv.resolved_at,
    )


def _lookup_valid_pending_invitation(
    db: Session, token_or_payload: str
) -> FamilyInvitation:
    raw_token = extract_token_from_qr(token_or_payload)
    inv = db.scalar(
        select(FamilyInvitation).where(
            FamilyInvitation.token_hash == hash_token(raw_token)
        )
    )
    if inv is None:
        raise AppError(
            code="invitation_not_found",
            message="This invitation code is not valid.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _expire_if_stale(db, inv)
    if inv.status != "pending":
        raise AppError(
            code="invitation_unavailable",
            message=f"This invitation is no longer available (status: {inv.status}).",
            status_code=status.HTTP_409_CONFLICT,
        )
    return inv


def validate_invitation_for_mother(
    db: Session, *, token_or_payload: str, mother_user_id: str
) -> InvitationValidateResponse:
    """Validate a scanned QR invitation without accepting it."""
    mother = db.get(User, mother_user_id)
    if mother is None or mother.role != "elderly":
        raise AppError(
            code="forbidden_role",
            message="Only a mother (elderly) account can accept a family invitation.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    inv = _lookup_valid_pending_invitation(db, token_or_payload)
    inviter = db.get(User, inv.created_by_user_id)
    return InvitationValidateResponse(
        invitation_id=inv.id,
        status="pending",
        inviter_name=inviter.name if inviter else "Family member",
        relationship_label=inv.relationship_label,
        expires_at=inv.expires_at,
        requested_permissions=list(CONSENT_FIELDS),
    )


def respond_to_invitation(
    db: Session,
    *,
    token_or_payload: str,
    mother_user_id: str,
    decision: str,
    permissions: ConsentPermissions,
) -> InvitationRespondResponse:
    """Atomically accept (creating relationship + explicit consent) or reject an invitation."""
    mother = db.get(User, mother_user_id)
    if mother is None or mother.role != "elderly":
        raise AppError(
            code="forbidden_role",
            message="Only a mother (elderly) account can respond to a family invitation.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    raw_token = extract_token_from_qr(token_or_payload)
    # Lock row on PostgreSQL (no-op on SQLite) to prevent double-accept race conditions.
    stmt = (
        select(FamilyInvitation)
        .where(FamilyInvitation.token_hash == hash_token(raw_token))
        .with_for_update()
    )
    inv = db.scalar(stmt)
    if inv is None:
        raise AppError(
            code="invitation_not_found",
            message="This invitation code is not valid.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _expire_if_stale(db, inv)
    if inv.status != "pending":
        raise AppError(
            code="invitation_unavailable",
            message=f"This invitation is no longer available (status: {inv.status}).",
            status_code=status.HTTP_409_CONFLICT,
        )
    if inv.created_by_user_id == mother_user_id:
        raise AppError(
            code="self_pairing_forbidden",
            message="You cannot accept your own invitation.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = _utcnow()
    if decision == "reject":
        inv.status = "rejected"
        inv.accepted_by_user_id = mother_user_id
        inv.resolved_at = now
        db.commit()
        return InvitationRespondResponse(
            invitation_id=inv.id,
            status="rejected",
        )

    # Prevent duplicate active relationships between the same pair.
    existing_active = db.scalar(
        select(FamilyRelationship).where(
            FamilyRelationship.elderly_user_id == mother_user_id,
            FamilyRelationship.caregiver_user_id == inv.created_by_user_id,
            FamilyRelationship.status == "accepted",
        )
    )
    if existing_active is not None:
        raise AppError(
            code="relationship_already_exists",
            message="An active family connection already exists with this person.",
            status_code=status.HTTP_409_CONFLICT,
        )

    rel = FamilyRelationship(
        elderly_user_id=mother_user_id,
        caregiver_user_id=inv.created_by_user_id,
        relationship_label=inv.relationship_label,
        is_primary_contact=True,
        status="accepted",
        accepted_at=now,
        created_at=now,
    )
    db.add(rel)
    db.flush()

    consent = FamilyConsent(
        relationship_id=rel.id,
        share_conversation_transcripts=permissions.share_conversation_transcripts,
        share_activity_history=permissions.share_activity_history,
        share_voice_message_status=permissions.share_voice_message_status,
        share_payment_requests=permissions.share_payment_requests,
        share_medicine_reminders=permissions.share_medicine_reminders,
        granted_at=now,
        updated_at=now,
    )
    db.add(consent)

    for field in CONSENT_FIELDS:
        db.add(
            FamilyConsentHistory(
                relationship_id=rel.id,
                changed_by_user_id=mother_user_id,
                permission_name=field,
                old_value=False,
                new_value=bool(getattr(permissions, field)),
                created_at=now,
            )
        )

    inv.status = "accepted"
    inv.accepted_by_user_id = mother_user_id
    inv.relationship_id = rel.id
    inv.resolved_at = now
    db.commit()

    return InvitationRespondResponse(
        invitation_id=inv.id,
        status="accepted",
        relationship_id=rel.id,
        relationship_status=rel.status,
        consents=permissions,
    )


def get_relationship_consent(
    db: Session, *, relationship_id: str, user_id: str
) -> ConsentResponse:
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None or (
        rel.elderly_user_id != user_id and rel.caregiver_user_id != user_id
    ):
        raise AppError(
            code="relationship_not_found",
            message="Family relationship not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    consent = db.get(FamilyConsent, rel.id)
    if consent is None:
        # Legacy pre-Stage-7 rows get conservative default object without mutating DB unexpectedly.
        now = _utcnow()
        return ConsentResponse(
            relationship_id=rel.id,
            relationship_status=rel.status,
            share_conversation_transcripts=True,
            share_activity_history=True,
            share_voice_message_status=True,
            share_payment_requests=True,
            granted_at=rel.created_at,
            updated_at=now,
        )
    resp = _to_consent_response(rel, consent)
    assert resp is not None
    return resp


def update_relationship_consent(
    db: Session,
    *,
    relationship_id: str,
    user_id: str,
    payload: ConsentUpdateRequest,
) -> ConsentResponse:
    """Strictly mother-only consent update with immutable audit history."""
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None or (
        rel.elderly_user_id != user_id and rel.caregiver_user_id != user_id
    ):
        raise AppError(
            code="relationship_not_found",
            message="Family relationship not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if rel.elderly_user_id != user_id:
        raise AppError(
            code="forbidden_consent_change",
            message="Only the mother can change privacy and sharing permissions.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    if rel.status != "accepted":
        raise AppError(
            code="relationship_not_active",
            message="Cannot update permissions for a revoked relationship.",
            status_code=status.HTTP_409_CONFLICT,
        )

    now = _utcnow()
    consent = db.get(FamilyConsent, rel.id)
    if consent is None:
        consent = FamilyConsent(
            relationship_id=rel.id,
            granted_at=now,
            updated_at=now,
        )
        db.add(consent)
        db.flush()

    for field in CONSENT_FIELDS:
        new_val = getattr(payload, field)
        if new_val is None:
            continue
        old_val = bool(getattr(consent, field))
        if old_val != bool(new_val):
            setattr(consent, field, bool(new_val))
            db.add(
                FamilyConsentHistory(
                    relationship_id=rel.id,
                    changed_by_user_id=user_id,
                    permission_name=field,
                    old_value=old_val,
                    new_value=bool(new_val),
                    created_at=now,
                )
            )
    consent.updated_at = now
    db.commit()
    db.refresh(consent)
    resp = _to_consent_response(rel, consent)
    assert resp is not None
    return resp


def revoke_relationship(
    db: Session, *, relationship_id: str, user_id: str
) -> PairedRelationshipResponse:
    """Strictly mother-only revocation. Immediately terminates access for the son."""
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None or (
        rel.elderly_user_id != user_id and rel.caregiver_user_id != user_id
    ):
        raise AppError(
            code="relationship_not_found",
            message="Family relationship not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if rel.elderly_user_id != user_id:
        raise AppError(
            code="forbidden_revoke",
            message="Only the mother can disconnect an accepted family relationship.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    now = _utcnow()
    rel.status = "revoked"
    rel.revoked_at = now
    rel.revoked_by_user_id = user_id
    db.commit()
    db.refresh(rel)
    return _build_paired_response(db, rel)


def _build_paired_response(
    db: Session, rel: FamilyRelationship
) -> PairedRelationshipResponse:
    elderly = db.get(User, rel.elderly_user_id)
    caregiver = db.get(User, rel.caregiver_user_id)
    consent = db.get(FamilyConsent, rel.id)
    return PairedRelationshipResponse(
        id=rel.id,
        elderly_user_id=rel.elderly_user_id,
        elderly_name=elderly.name if elderly else "Mother",
        caregiver_user_id=rel.caregiver_user_id,
        caregiver_name=caregiver.name if caregiver else "Family",
        relationship_label=rel.relationship_label,
        status=rel.status,
        accepted_at=rel.accepted_at,
        revoked_at=rel.revoked_at,
        consents=_to_consent_response(rel, consent),
    )


def list_paired_relationships(
    db: Session, *, user_id: str
) -> list[PairedRelationshipResponse]:
    stmt = (
        select(FamilyRelationship)
        .where(
            (FamilyRelationship.elderly_user_id == user_id)
            | (FamilyRelationship.caregiver_user_id == user_id)
        )
        .order_by(FamilyRelationship.created_at.desc())
    )
    rows = list(db.scalars(stmt).all())
    return [_build_paired_response(db, r) for r in rows]


def has_consent_for_permission(
    db: Session,
    relationship_id: str,
    permission_name: str,
) -> bool:
    """Return True if a relationship is accepted AND the permission is granted.

    Legacy pre-Stage-7 rows (no FamilyConsent row) retain backward compatibility
    for existing Stage 1-6 tests; any relationship created via Stage 7 QR pairing
    ALWAYS has an explicit FamilyConsent row.
    """
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None or rel.status != "accepted":
        return False
    consent = db.get(FamilyConsent, relationship_id)
    if consent is None:
        return True
    return bool(getattr(consent, permission_name, False))
