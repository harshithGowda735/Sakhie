"""Service layer for music action lifecycle, idempotency, acks, and dashboard visibility."""

from datetime import datetime, timezone
import json

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import FamilyActivityEvent, FamilyRelationship, MusicAction
from app.schemas.music import (
    MusicActionAckRequest,
    MusicActionParameters,
    MusicActionPayload,
)
from app.services.family_visibility_service import record_activity_event
from app.services.music_intent import DetectedMusicIntent
from app.services.pairing_service import has_consent_for_permission


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _to_payload(row: MusicAction) -> MusicActionPayload:
    try:
        raw_params = json.loads(row.parameters_json or "{}")
    except Exception:
        raw_params = {}
    return MusicActionPayload(
        id=row.id,
        intent=row.intent,  # type: ignore[arg-type]
        parameters=MusicActionParameters.model_validate(raw_params),
        status=row.status,  # type: ignore[arg-type]
        source_utterance=row.source_utterance,
        session_id=row.session_id,
        selected_track_title=row.selected_track_title,
        selected_track_artist=row.selected_track_artist,
        error_code=row.error_code,
        error_message=row.error_message,
        created_at=row.created_at,
        updated_at=row.updated_at,
        completed_at=row.completed_at,
    )


def create_music_action(
    db: Session,
    *,
    user_id: str,
    detected: DetectedMusicIntent,
    session_id: str | None = None,
    event_id: str | None = None,
    idempotency_key: str | None = None,
) -> tuple[MusicActionPayload, bool]:
    """Create a validated music action (idempotent per user + idempotency_key).

    Never marks the action ``completed`` here — Android must acknowledge actual playback.
    """
    cleaned_key = (idempotency_key or "").strip() or None
    if cleaned_key:
        existing = db.scalar(
            select(MusicAction).where(
                MusicAction.user_id == user_id,
                MusicAction.idempotency_key == cleaned_key,
            )
        )
        if existing is not None:
            return _to_payload(existing), True

    # Link primary active family relationship (if any) for consent-gated visibility.
    rel = db.scalar(
        select(FamilyRelationship)
        .where(
            FamilyRelationship.elderly_user_id == user_id,
            FamilyRelationship.status == "accepted",
        )
        .order_by(FamilyRelationship.is_primary_contact.desc())
        .limit(1)
    )

    initial_status = (
        "awaiting_clarification"
        if detected.intent == "UNKNOWN_MUSIC_REQUEST"
        else "queued"
    )
    now = _utcnow()
    summary = (
        f"Music clarification needed: {detected.source_utterance}"
        if initial_status == "awaiting_clarification"
        else f"Music action queued: {detected.intent}"
    )

    activity_event_id: str | None = None
    if rel is not None:
        events = record_activity_event(
            db=db,
            elderly_user_id=user_id,
            relationship_id=rel.id,
            action_type="music_action",
            source="mother",
            status_value="requested",
            summary_text=summary,
            session_id=session_id,
            event_id=event_id,
            user_utterance=detected.source_utterance,
            understood_intent=detected.intent,
            commit=False,
        )
        if events:
            activity_event_id = events[0].id

    row = MusicAction(
        user_id=user_id,
        relationship_id=rel.id if rel else None,
        session_id=session_id,
        activity_event_id=activity_event_id,
        idempotency_key=cleaned_key,
        intent=detected.intent,
        parameters_json=json.dumps(detected.parameters.model_dump()),
        source_utterance=detected.source_utterance,
        status=initial_status,
        created_at=now,
        updated_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_payload(row), False


def list_user_music_actions(
    db: Session,
    *,
    user_id: str,
    status_filter: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[MusicActionPayload], int]:
    conditions = [MusicAction.user_id == user_id]
    if status_filter:
        conditions.append(MusicAction.status == status_filter)
    total = db.scalar(select(func.count(MusicAction.id)).where(*conditions)) or 0
    rows = list(
        db.scalars(
            select(MusicAction)
            .where(*conditions)
            .order_by(MusicAction.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_payload(r) for r in rows], int(total)


def get_user_music_action(
    db: Session, *, action_id: str, user_id: str
) -> MusicActionPayload:
    row = db.get(MusicAction, action_id)
    if row is None or row.user_id != user_id:
        raise AppError(
            code="music_action_not_found",
            message="Music action not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return _to_payload(row)


def acknowledge_music_action(
    db: Session,
    *,
    action_id: str,
    user_id: str,
    payload: MusicActionAckRequest,
) -> MusicActionPayload:
    """Record the actual execution result reported by the mother's Android phone."""
    row = db.get(MusicAction, action_id)
    if row is None or row.user_id != user_id:
        raise AppError(
            code="music_action_not_found",
            message="Music action not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    # Terminal states remain idempotent so retried acks never corrupt history.
    if row.status in ("completed", "failed", "cancelled") and payload.status == row.status:
        return _to_payload(row)

    now = _utcnow()
    row.status = payload.status
    if payload.selected_track_title is not None:
        row.selected_track_title = payload.selected_track_title.strip() or None
    if payload.selected_track_artist is not None:
        row.selected_track_artist = payload.selected_track_artist.strip() or None
    if payload.error_code is not None:
        row.error_code = payload.error_code.strip() or None
    if payload.error_message is not None:
        row.error_message = payload.error_message.strip() or None
    row.updated_at = now
    if payload.status in ("completed", "failed", "cancelled"):
        row.completed_at = now

    # Sync linked FamilyActivityEvent truthfully (never claim completed on failure!).
    if row.activity_event_id:
        activity = db.get(FamilyActivityEvent, row.activity_event_id)
        if activity is not None:
            if payload.status == "completed":
                activity.status = "completed"
                track = row.selected_track_title or row.intent
                activity.summary_text = f"Music playback completed: {track}"
            elif payload.status == "failed":
                activity.status = "failed"
                reason = row.error_message or row.error_code or "Playback failed"
                activity.summary_text = f"Music playback failed: {reason}"
            elif payload.status == "cancelled":
                activity.status = "cancelled"
                activity.summary_text = "Music playback cancelled."
            else:
                activity.status = "requested"

    db.commit()
    db.refresh(row)
    return _to_payload(row)


def list_family_music_actions(
    db: Session,
    *,
    caregiver_user_id: str,
    limit: int = 30,
    offset: int = 0,
) -> tuple[list[MusicActionPayload], int]:
    """Authorized son's view of music actions (strictly consent-gated)."""
    rels = list(
        db.scalars(
            select(FamilyRelationship).where(
                FamilyRelationship.caregiver_user_id == caregiver_user_id,
                FamilyRelationship.status == "accepted",
            )
        ).all()
    )
    if not rels:
        return [], 0

    consented = [
        r for r in rels if has_consent_for_permission(db, r.id, "share_activity_history")
    ]
    if not consented:
        raise AppError(
            code="consent_required",
            message="Your mother has not granted permission to share activity history.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    rel_ids = [r.id for r in consented]
    conditions = [MusicAction.relationship_id.in_(rel_ids)]
    total = db.scalar(select(func.count(MusicAction.id)).where(*conditions)) or 0
    rows = list(
        db.scalars(
            select(MusicAction)
            .where(*conditions)
            .order_by(MusicAction.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_payload(r) for r in rows], int(total)
