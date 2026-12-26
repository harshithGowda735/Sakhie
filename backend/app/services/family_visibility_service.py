"""Service layer for authorized family conversation history, activity timeline, and payment requests."""

from datetime import datetime, timezone

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import (
    ConversationEvent,
    ConversationSession,
    FamilyActivityEvent,
    FamilyRelationship,
    PaymentRequest,
    User,
)
from app.schemas.family_visibility import (
    FamilyActivityEventResponse,
    FamilyConversationDetailResponse,
    FamilyConversationMessage,
    FamilyConversationSummary,
    PaymentDecision,
    PaymentRequestResponse,
)
from app.services.pairing_service import has_consent_for_permission

NO_PAYMENT_INITIAL_NOTE = (
    "No payment executed. Stage 6 records payment requests for review only."
)
NO_PAYMENT_APPROVED_NOTE = (
    "No payment executed. Approved for future processing only; "
    "Stage 6 does not initiate bank or UPI transactions."
)
NO_PAYMENT_REJECTED_NOTE = "No payment executed. Request rejected by caregiver."
NO_PAYMENT_CANCELLED_NOTE = "No payment executed. Request cancelled."


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _get_primary_relationships_for_elderly(
    db: Session, elderly_user_id: str
) -> list[FamilyRelationship]:
    """Return active (accepted) family relationships for an elderly user (primary first)."""
    stmt = (
        select(FamilyRelationship)
        .where(
            FamilyRelationship.elderly_user_id == elderly_user_id,
            FamilyRelationship.status == "accepted",
        )
        .order_by(FamilyRelationship.is_primary_contact.desc())
    )
    return list(db.scalars(stmt).all())


def _get_caregiver_relationships(
    db: Session, caregiver_user_id: str
) -> list[FamilyRelationship]:
    """Return active (accepted) family relationships where the active user is the caregiver."""
    stmt = select(FamilyRelationship).where(
        FamilyRelationship.caregiver_user_id == caregiver_user_id,
        FamilyRelationship.status == "accepted",
    )
    return list(db.scalars(stmt).all())


def _filter_consented_relationships(
    db: Session,
    rels: list[FamilyRelationship],
    permission_name: str,
) -> list[FamilyRelationship]:
    """Keep only accepted relationships where the mother has granted permission_name."""
    if not rels:
        return []
    allowed = [r for r in rels if has_consent_for_permission(db, r.id, permission_name)]
    if not allowed:
        raise AppError(
            code="consent_required",
            message=(
                "Your mother has not granted permission to share this information "
                f"({permission_name})."
            ),
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return allowed


def record_activity_event(
    db: Session,
    elderly_user_id: str,
    action_type: str,
    source: str,
    status_value: str,
    summary_text: str,
    relationship_id: str | None = None,
    session_id: str | None = None,
    event_id: str | None = None,
    user_utterance: str | None = None,
    understood_intent: str | None = None,
    commit: bool = True,
) -> list[FamilyActivityEvent]:
    """Record a traceable family activity event for authorized relationship(s)."""
    if relationship_id:
        rel_ids = [relationship_id]
    else:
        rels = _get_primary_relationships_for_elderly(db, elderly_user_id)
        if not rels:
            return []
        rel_ids = [r.id for r in rels]

    created: list[FamilyActivityEvent] = []
    now = _utcnow()
    for rel_id in rel_ids:
        ev = FamilyActivityEvent(
            relationship_id=rel_id,
            elderly_user_id=elderly_user_id,
            session_id=session_id,
            event_id=event_id,
            action_type=action_type,
            source=source,
            status=status_value,
            summary_text=summary_text,
            user_utterance=user_utterance,
            understood_intent=understood_intent,
            created_at=now,
        )
        db.add(ev)
        created.append(ev)

    if commit:
        db.commit()
        for ev in created:
            db.refresh(ev)
    else:
        db.flush()
    return created


def record_payment_request(
    db: Session,
    elderly_user_id: str,
    source_utterance: str,
    payee_or_description: str,
    amount_text: str | None = None,
    session_id: str | None = None,
    event_id: str | None = None,
) -> list[PaymentRequest]:
    """Record a payment request strictly as pending_review (NEVER executes payment)."""
    rels = _get_primary_relationships_for_elderly(db, elderly_user_id)
    if not rels:
        return []

    now = _utcnow()
    amount_suffix = f" ({amount_text})" if amount_text else ""
    summary = (
        f"Payment request awaiting review: {payee_or_description}{amount_suffix}. "
        "No payment has been executed."
    )

    created_requests: list[PaymentRequest] = []
    for rel in rels:
        activity = FamilyActivityEvent(
            relationship_id=rel.id,
            elderly_user_id=elderly_user_id,
            session_id=session_id,
            event_id=event_id,
            action_type="payment_request",
            source="mother",
            status="awaiting_approval",
            summary_text=summary,
            user_utterance=source_utterance,
            understood_intent="payment_request_blocked_for_review",
            created_at=now,
        )
        db.add(activity)
        db.flush()

        req = PaymentRequest(
            relationship_id=rel.id,
            elderly_user_id=elderly_user_id,
            session_id=session_id,
            activity_event_id=activity.id,
            source_utterance=source_utterance,
            payee_or_description=payee_or_description,
            amount_text=amount_text,
            status="pending_review",
            execution_note=NO_PAYMENT_INITIAL_NOTE,
            created_at=now,
            updated_at=now,
        )
        db.add(req)
        created_requests.append(req)

    db.commit()
    for req in created_requests:
        db.refresh(req)
    return created_requests


def list_family_conversations(
    db: Session,
    caregiver_user_id: str,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[FamilyConversationSummary], int]:
    """List paginated conversation sessions belonging to linked & consented mothers."""
    rels = _get_caregiver_relationships(db, caregiver_user_id)
    if not rels:
        return [], 0
    consented = _filter_consented_relationships(
        db, rels, "share_conversation_transcripts"
    )
    elderly_ids = list({r.elderly_user_id for r in consented})

    total = (
        db.scalar(
            select(func.count(ConversationSession.id)).where(
                ConversationSession.user_id.in_(elderly_ids)
            )
        )
        or 0
    )
    stmt = (
        select(ConversationSession)
        .where(ConversationSession.user_id.in_(elderly_ids))
        .order_by(ConversationSession.last_activity_at.desc())
        .limit(limit)
        .offset(offset)
    )
    sessions = list(db.scalars(stmt).all())

    items: list[FamilyConversationSummary] = []
    for s in sessions:
        elderly = db.get(User, s.user_id) if s.user_id else None
        msg_count = (
            db.scalar(
                select(func.count(ConversationEvent.id)).where(
                    ConversationEvent.session_id == s.id
                )
            )
            or 0
        )
        latest_event = db.scalar(
            select(ConversationEvent)
            .where(ConversationEvent.session_id == s.id)
            .order_by(ConversationEvent.created_at.desc())
            .limit(1)
        )
        items.append(
            FamilyConversationSummary(
                id=s.id,
                elderly_user_id=s.user_id or "",
                elderly_name=elderly.name if elderly else "Mother",
                language_code=s.language_code,
                status=s.status,
                is_mock=s.is_mock,
                message_count=int(msg_count),
                latest_text=latest_event.summary_text if latest_event else None,
                audio_retained=False,
                started_at=s.started_at,
                last_activity_at=s.last_activity_at,
                ended_at=s.ended_at,
            )
        )
    return items, int(total)


def get_family_conversation_detail(
    db: Session,
    caregiver_user_id: str,
    session_id: str,
) -> FamilyConversationDetailResponse:
    """Return full chronological transcript + linked activities for an authorized session."""
    rels = _get_caregiver_relationships(db, caregiver_user_id)
    consented = _filter_consented_relationships(
        db, rels, "share_conversation_transcripts"
    ) if rels else []
    elderly_ids = {r.elderly_user_id for r in consented}
    rel_ids = {r.id for r in consented}

    session = db.get(ConversationSession, session_id)
    if session is None or session.user_id not in elderly_ids:
        raise AppError(
            code="conversation_not_found",
            message="Conversation session not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    elderly = db.get(User, session.user_id) if session.user_id else None
    events = list(
        db.scalars(
            select(ConversationEvent)
            .where(ConversationEvent.session_id == session.id)
            .order_by(
                ConversationEvent.sequence_number.asc().nulls_last(),
                ConversationEvent.created_at.asc(),
            )
        ).all()
    )
    activities = list(
        db.scalars(
            select(FamilyActivityEvent)
            .where(
                FamilyActivityEvent.session_id == session.id,
                FamilyActivityEvent.relationship_id.in_(rel_ids),
            )
            .order_by(FamilyActivityEvent.created_at.asc())
        ).all()
    )

    return FamilyConversationDetailResponse(
        id=session.id,
        elderly_user_id=session.user_id or "",
        elderly_name=elderly.name if elderly else "Mother",
        language_code=session.language_code,
        status=session.status,
        is_mock=session.is_mock,
        audio_retained=False,
        started_at=session.started_at,
        last_activity_at=session.last_activity_at,
        ended_at=session.ended_at,
        messages=[
            FamilyConversationMessage(
                id=e.id,
                role=e.role,
                event_type=e.event_type,
                text=e.summary_text,
                language_code=e.language_code,
                is_mock=e.is_mock,
                audio_retained=False,
                created_at=e.created_at,
            )
            for e in events
        ],
        activities=[_to_activity_response(a) for a in activities],
    )


def _to_activity_response(a: FamilyActivityEvent) -> FamilyActivityEventResponse:
    return FamilyActivityEventResponse(
        id=a.id,
        relationship_id=a.relationship_id,
        elderly_user_id=a.elderly_user_id,
        session_id=a.session_id,
        event_id=a.event_id,
        action_type=a.action_type,
        source=a.source,  # type: ignore[arg-type]
        status=a.status,  # type: ignore[arg-type]
        summary_text=a.summary_text,
        user_utterance=a.user_utterance,
        understood_intent=a.understood_intent,
        created_at=a.created_at,
    )


def _to_payment_response(p: PaymentRequest) -> PaymentRequestResponse:
    return PaymentRequestResponse(
        id=p.id,
        relationship_id=p.relationship_id,
        elderly_user_id=p.elderly_user_id,
        session_id=p.session_id,
        activity_event_id=p.activity_event_id,
        source_utterance=p.source_utterance,
        payee_or_description=p.payee_or_description,
        amount_text=p.amount_text,
        status=p.status,  # type: ignore[arg-type]
        reviewed_by_user_id=p.reviewed_by_user_id,
        reviewed_at=p.reviewed_at,
        decision_note=p.decision_note,
        execution_note=p.execution_note,
        payment_executed=False,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


def list_family_activity(
    db: Session,
    caregiver_user_id: str,
    status_filter: str | None = None,
    limit: int = 30,
    offset: int = 0,
) -> tuple[list[FamilyActivityEventResponse], int]:
    """List paginated chronological activity events for authorized & consented relationships."""
    rels = _get_caregiver_relationships(db, caregiver_user_id)
    if not rels:
        return [], 0
    consented = _filter_consented_relationships(db, rels, "share_activity_history")
    rel_ids = [r.id for r in consented]

    conditions = [FamilyActivityEvent.relationship_id.in_(rel_ids)]
    if status_filter:
        conditions.append(FamilyActivityEvent.status == status_filter)

    total = (
        db.scalar(select(func.count(FamilyActivityEvent.id)).where(*conditions)) or 0
    )
    rows = list(
        db.scalars(
            select(FamilyActivityEvent)
            .where(*conditions)
            .order_by(FamilyActivityEvent.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_activity_response(r) for r in rows], int(total)


def list_payment_requests(
    db: Session,
    caregiver_user_id: str,
    status_filter: str | None = None,
    limit: int = 30,
    offset: int = 0,
) -> tuple[list[PaymentRequestResponse], int, int]:
    """List paginated payment requests for authorized & consented relationships."""
    rels = _get_caregiver_relationships(db, caregiver_user_id)
    if not rels:
        return [], 0, 0
    consented = _filter_consented_relationships(db, rels, "share_payment_requests")
    rel_ids = [r.id for r in consented]

    base_cond = [PaymentRequest.relationship_id.in_(rel_ids)]
    pending_count = (
        db.scalar(
            select(func.count(PaymentRequest.id)).where(
                *base_cond,
                PaymentRequest.status == "pending_review",
            )
        )
        or 0
    )

    conditions = list(base_cond)
    if status_filter:
        conditions.append(PaymentRequest.status == status_filter)

    total = db.scalar(select(func.count(PaymentRequest.id)).where(*conditions)) or 0
    rows = list(
        db.scalars(
            select(PaymentRequest)
            .where(*conditions)
            .order_by(PaymentRequest.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_payment_response(r) for r in rows], int(total), int(pending_count)


def decide_payment_request(
    db: Session,
    caregiver_user_id: str,
    request_id: str,
    decision: PaymentDecision,
    note: str | None = None,
) -> PaymentRequestResponse:
    """Record a caregiver's review decision ONLY — NEVER executes any payment."""
    rels = _get_caregiver_relationships(db, caregiver_user_id)
    consented = (
        _filter_consented_relationships(db, rels, "share_payment_requests")
        if rels
        else []
    )
    rel_ids = {r.id for r in consented}

    req = db.get(PaymentRequest, request_id)
    if req is None or req.relationship_id not in rel_ids:
        raise AppError(
            code="payment_request_not_found",
            message="Payment request not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    now = _utcnow()
    req.status = decision
    req.reviewed_by_user_id = caregiver_user_id
    req.reviewed_at = now
    req.decision_note = (note or "").strip() or None
    req.updated_at = now

    if decision == "approved_for_future":
        req.execution_note = NO_PAYMENT_APPROVED_NOTE
        activity_status = "accepted"
    elif decision == "rejected":
        req.execution_note = NO_PAYMENT_REJECTED_NOTE
        activity_status = "rejected"
    else:
        req.execution_note = NO_PAYMENT_CANCELLED_NOTE
        activity_status = "cancelled"

    if req.activity_event_id:
        activity = db.get(FamilyActivityEvent, req.activity_event_id)
        if activity is not None:
            activity.status = activity_status

    db.commit()
    db.refresh(req)
    return _to_payment_response(req)
