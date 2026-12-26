"""Stage 10A trusted contacts, help request workflow, and honest alert delivery tracking.

HONESTY GUARANTEE:
- Never claims a call connected merely because the Android dialer opened.
- Never claims a push alert was delivered without a configured push provider
  (default ``alert_delivery_status = "pending_no_push_provider"``).
- Never lets an unrelated account manage trusted contacts or view safety events.
"""

from datetime import datetime, timezone
import re

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import (
    EmergencyEvent,
    FamilyRelationship,
    HelpRequest,
    TrustedContact,
)
from app.schemas.safety import (
    EmergencyEventResponse,
    HelpRequestCreateRequest,
    HelpRequestEventPayload,
    HelpRequestResponse,
    TrustedContactCreateRequest,
    TrustedContactResponse,
    TrustedContactUpdateRequest,
)

_PHONE_CLEAN_RE = re.compile(r"[^\d+]")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _normalize_phone(raw: str) -> str:
    cleaned = _PHONE_CLEAN_RE.sub("", raw.strip())
    digits_only = cleaned.lstrip("+")
    if not digits_only.isdigit() or not (7 <= len(digits_only) <= 15):
        raise AppError(
            code="invalid_phone_number",
            message="Please enter a valid phone number (7 to 15 digits).",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return cleaned


def _require_relationship_member(
    db: Session, user_id: str, relationship_id: str
) -> FamilyRelationship:
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None or (
        rel.elderly_user_id != user_id and rel.caregiver_user_id != user_id
    ):
        raise AppError(
            code="relationship_not_found",
            message="Authorized family relationship not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if rel.status != "accepted":
        raise AppError(
            code="relationship_not_active",
            message="This family connection is no longer active.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return rel


def _to_contact_response(c: TrustedContact) -> TrustedContactResponse:
    return TrustedContactResponse(
        id=c.id,
        relationship_id=c.relationship_id,
        contact_name=c.contact_name,
        relationship_label=c.relationship_label,
        phone_number=c.phone_number,
        priority=c.priority,
        contact_type=c.contact_type,
        is_active=c.is_active,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def _to_event_response(e: EmergencyEvent) -> EmergencyEventResponse:
    return EmergencyEventResponse(
        id=e.id,
        help_request_id=e.help_request_id,
        event_type=e.event_type,
        details=e.details,
        created_at=e.created_at,
    )


def _to_help_response(db: Session, h: HelpRequest) -> HelpRequestResponse:
    events = list(
        db.scalars(
            select(EmergencyEvent)
            .where(EmergencyEvent.help_request_id == h.id)
            .order_by(EmergencyEvent.created_at.asc())
        ).all()
    )
    return HelpRequestResponse(
        id=h.id,
        intent=h.intent,
        is_urgent=h.is_urgent,
        status=h.status,
        source_utterance=h.source_utterance,
        selected_contact_id=h.selected_contact_id,
        alert_delivery_status=h.alert_delivery_status,
        confirmed_at=h.confirmed_at,
        cancelled_at=h.cancelled_at,
        created_at=h.created_at,
        updated_at=h.updated_at,
        events=[_to_event_response(e) for e in events],
    )


def create_trusted_contact(
    db: Session, *, user_id: str, payload: TrustedContactCreateRequest
) -> TrustedContactResponse:
    rel = _require_relationship_member(db, user_id, payload.relationship_id)
    phone = _normalize_phone(payload.phone_number)
    now = _utcnow()
    contact = TrustedContact(
        relationship_id=rel.id,
        elderly_user_id=rel.elderly_user_id,
        created_by_user_id=user_id,
        contact_name=payload.contact_name.strip(),
        relationship_label=payload.relationship_label.strip(),
        phone_number=phone,
        priority=payload.priority,
        contact_type=payload.contact_type,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return _to_contact_response(contact)


def list_trusted_contacts(
    db: Session, *, user_id: str
) -> list[TrustedContactResponse]:
    rels = list(
        db.scalars(
            select(FamilyRelationship).where(
                FamilyRelationship.status == "accepted",
                (FamilyRelationship.elderly_user_id == user_id)
                | (FamilyRelationship.caregiver_user_id == user_id),
            )
        ).all()
    )
    if not rels:
        return []
    rel_ids = [r.id for r in rels]
    rows = list(
        db.scalars(
            select(TrustedContact)
            .where(TrustedContact.relationship_id.in_(rel_ids))
            .order_by(TrustedContact.priority.asc(), TrustedContact.created_at.asc())
        ).all()
    )
    return [_to_contact_response(c) for c in rows]


def update_trusted_contact(
    db: Session,
    *,
    user_id: str,
    contact_id: str,
    payload: TrustedContactUpdateRequest,
) -> TrustedContactResponse:
    contact = db.get(TrustedContact, contact_id)
    if contact is None:
        raise AppError(
            code="contact_not_found",
            message="Trusted contact not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _require_relationship_member(db, user_id, contact.relationship_id)

    if payload.contact_name is not None:
        contact.contact_name = payload.contact_name.strip()
    if payload.relationship_label is not None:
        contact.relationship_label = payload.relationship_label.strip()
    if payload.phone_number is not None:
        contact.phone_number = _normalize_phone(payload.phone_number)
    if payload.priority is not None:
        contact.priority = payload.priority
    if payload.contact_type is not None:
        contact.contact_type = payload.contact_type
    if payload.is_active is not None:
        contact.is_active = payload.is_active
    contact.updated_at = _utcnow()
    db.commit()
    db.refresh(contact)
    return _to_contact_response(contact)


def delete_trusted_contact(
    db: Session, *, user_id: str, contact_id: str
) -> None:
    contact = db.get(TrustedContact, contact_id)
    if contact is None:
        raise AppError(
            code="contact_not_found",
            message="Trusted contact not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _require_relationship_member(db, user_id, contact.relationship_id)
    db.delete(contact)
    db.commit()


def create_help_request(
    db: Session, *, mother_user_id: str, payload: HelpRequestCreateRequest
) -> HelpRequestResponse:
    cleaned_key = (payload.idempotency_key or "").strip() or None
    if cleaned_key:
        existing = db.scalar(
            select(HelpRequest).where(
                HelpRequest.elderly_user_id == mother_user_id,
                HelpRequest.idempotency_key == cleaned_key,
            )
        )
        if existing is not None:
            return _to_help_response(db, existing)

    rel = db.scalar(
        select(FamilyRelationship)
        .where(
            FamilyRelationship.elderly_user_id == mother_user_id,
            FamilyRelationship.status == "accepted",
        )
        .order_by(FamilyRelationship.is_primary_contact.desc())
        .limit(1)
    )
    now = _utcnow()
    req = HelpRequest(
        elderly_user_id=mother_user_id,
        relationship_id=rel.id if rel else None,
        selected_contact_id=payload.selected_contact_id,
        session_id=payload.session_id,
        intent=payload.intent,
        is_urgent=payload.is_urgent,
        status="awaiting_confirmation" if not payload.is_urgent else "contact_selected",
        source_utterance=payload.source_utterance.strip(),
        idempotency_key=cleaned_key,
        alert_delivery_status="pending_no_push_provider",
        created_at=now,
        updated_at=now,
    )
    db.add(req)
    db.flush()
    db.add(
        EmergencyEvent(
            help_request_id=req.id,
            event_type="help_request_created",
            details=f"intent={payload.intent}, urgent={payload.is_urgent}",
            created_at=now,
        )
    )
    db.commit()
    db.refresh(req)
    return _to_help_response(db, req)


def confirm_help_request(
    db: Session, *, mother_user_id: str, request_id: str
) -> HelpRequestResponse:
    req = db.get(HelpRequest, request_id)
    if req is None or req.elderly_user_id != mother_user_id:
        raise AppError(
            code="help_request_not_found",
            message="Help request not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    now = _utcnow()
    req.status = "initiating_contact"
    req.confirmed_at = now
    req.updated_at = now
    db.add(
        EmergencyEvent(
            help_request_id=req.id,
            event_type="mother_confirmed",
            details="Mother confirmed opening the dialer.",
            created_at=now,
        )
    )
    db.commit()
    db.refresh(req)
    return _to_help_response(db, req)


def cancel_help_request(
    db: Session, *, mother_user_id: str, request_id: str
) -> HelpRequestResponse:
    req = db.get(HelpRequest, request_id)
    if req is None or req.elderly_user_id != mother_user_id:
        raise AppError(
            code="help_request_not_found",
            message="Help request not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    now = _utcnow()
    req.status = "cancelled"
    req.cancelled_at = now
    req.updated_at = now
    db.add(
        EmergencyEvent(
            help_request_id=req.id,
            event_type="cancelled",
            details="Cancelled by mother.",
            created_at=now,
        )
    )
    db.commit()
    db.refresh(req)
    return _to_help_response(db, req)


def record_help_event(
    db: Session,
    *,
    mother_user_id: str,
    request_id: str,
    payload: HelpRequestEventPayload,
) -> HelpRequestResponse:
    req = db.get(HelpRequest, request_id)
    if req is None or req.elderly_user_id != mother_user_id:
        raise AppError(
            code="help_request_not_found",
            message="Help request not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    now = _utcnow()
    if payload.event_type == "dialer_opened":
        # NEVER claim contact_connected merely because the dialer opened!
        req.status = "contact_attempted"
    elif payload.event_type in ("contact_attempted", "contact_connected", "failed"):
        req.status = payload.event_type
    req.updated_at = now
    db.add(
        EmergencyEvent(
            help_request_id=req.id,
            event_type=payload.event_type,
            details=payload.details,
            created_at=now,
        )
    )
    db.commit()
    db.refresh(req)
    return _to_help_response(db, req)


def list_mother_help_requests(
    db: Session, *, mother_user_id: str
) -> list[HelpRequestResponse]:
    rows = list(
        db.scalars(
            select(HelpRequest)
            .where(HelpRequest.elderly_user_id == mother_user_id)
            .order_by(HelpRequest.created_at.desc())
            .limit(50)
        ).all()
    )
    return [_to_help_response(db, r) for r in rows]


def list_family_safety_events(
    db: Session, *, caregiver_user_id: str
) -> list[HelpRequestResponse]:
    rels = list(
        db.scalars(
            select(FamilyRelationship).where(
                FamilyRelationship.caregiver_user_id == caregiver_user_id,
                FamilyRelationship.status == "accepted",
            )
        ).all()
    )
    if not rels:
        return []
    rel_ids = [r.id for r in rels]
    rows = list(
        db.scalars(
            select(HelpRequest)
            .where(HelpRequest.relationship_id.in_(rel_ids))
            .order_by(HelpRequest.created_at.desc())
            .limit(50)
        ).all()
    )
    return [_to_help_response(db, r) for r in rows]
