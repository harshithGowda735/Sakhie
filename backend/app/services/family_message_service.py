"""Service layer for genuine son-to-mother voice message upload, validation, and lifecycle."""

import io
import wave
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.db.models import FamilyRelationship, FamilyVoiceMessage, User
from app.schemas.family_message import (
    FamilyRelationshipSummary,
    FamilyVoiceMessageResponse,
)
from app.services.audio_storage import AudioStorage
from app.services.family_visibility_service import record_activity_event


@dataclass(frozen=True)
class ValidatedVoiceMessageAudio:
    """Validated genuine recording bytes and detected container metadata."""

    data: bytes
    extension: str
    content_type: str
    duration_seconds: float | None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _detect_audio_magic(data: bytes) -> tuple[str, str] | None:
    """Validate actual file content magic bytes (never trusting filename/MIME alone)."""
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav", "audio/wav"
    if data.startswith(b"ID3") or (
        len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0
    ):
        return "mp3", "audio/mpeg"
    if data.startswith(b"OggS"):
        return "ogg", "audio/ogg"
    if data.startswith(b"fLaC"):
        return "flac", "audio/flac"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "m4a", "audio/mp4"
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        return "webm", "audio/webm"
    return None


def validate_voice_message_audio(
    data: bytes,
    settings: Settings,
) -> ValidatedVoiceMessageAudio:
    """Validate non-empty size, real magic bytes, and WAV duration limits."""
    if not data:
        raise AppError(
            code="invalid_audio",
            message="Uploaded voice message audio is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if len(data) > settings.voice_message_max_bytes:
        raise AppError(
            code="audio_too_large",
            message=(
                f"Voice message exceeds the maximum size of "
                f"{settings.voice_message_max_bytes // (1024 * 1024)} MB."
            ),
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    detected = _detect_audio_magic(data)
    if detected is None:
        raise AppError(
            code="unsupported_audio_format",
            message="Audio file content is not a supported format (WAV, MP3, OGG, FLAC, M4A, WebM).",
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        )

    ext, content_type = detected
    duration_seconds: float | None = None
    if ext == "wav":
        try:
            with wave.open(io.BytesIO(data), "rb") as wf:
                rate = wf.getframerate()
                if rate <= 0:
                    raise ValueError("invalid sample rate")
                duration_seconds = wf.getnframes() / float(rate)
        except Exception as exc:
            raise AppError(
                code="invalid_audio",
                message="Uploaded WAV voice message could not be parsed.",
                status_code=status.HTTP_400_BAD_REQUEST,
            ) from exc

        if duration_seconds > settings.voice_message_max_duration_seconds:
            raise AppError(
                code="audio_too_long",
                message=(
                    f"Voice message duration ({duration_seconds:.1f}s) exceeds the "
                    f"{settings.voice_message_max_duration_seconds:.0f}-second limit."
                ),
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

    return ValidatedVoiceMessageAudio(
        data=data,
        extension=ext,
        content_type=content_type,
        duration_seconds=duration_seconds,
    )


def to_message_response(msg: FamilyVoiceMessage) -> FamilyVoiceMessageResponse:
    """Map ORM row to public API response (never exposing storage_key)."""
    return FamilyVoiceMessageResponse(
        id=msg.id,
        relationship_id=msg.relationship_id,
        sender_user_id=msg.sender_user_id,
        recipient_user_id=msg.recipient_user_id,
        content_type=msg.content_type,
        file_size_bytes=msg.file_size_bytes,
        duration_seconds=msg.duration_seconds,
        status=msg.status,  # type: ignore[arg-type]
        audio_endpoint=f"/api/v1/family/messages/{msg.id}/audio",
        created_at=msg.created_at,
        delivered_at=msg.delivered_at,
        played_at=msg.played_at,
    )


def create_voice_message(
    db: Session,
    storage: AudioStorage,
    settings: Settings,
    sender_user_id: str,
    relationship_id: str,
    audio_bytes: bytes,
    idempotency_key: str | None = None,
) -> tuple[FamilyVoiceMessage, bool]:
    """Validate ownership & audio, store original bytes, and persist message metadata.

    Returns (message, replayed).
    """
    cleaned_key = (idempotency_key or "").strip() or None
    if cleaned_key:
        existing = db.scalar(
            select(FamilyVoiceMessage).where(
                FamilyVoiceMessage.sender_user_id == sender_user_id,
                FamilyVoiceMessage.idempotency_key == cleaned_key,
            )
        )
        if existing is not None:
            return existing, True

    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None:
        raise AppError(
            code="relationship_not_found",
            message="Family relationship not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if rel.caregiver_user_id != sender_user_id:
        raise AppError(
            code="forbidden_relationship_access",
            message="Only the authorized sender in this family relationship can send a voice message.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    if rel.status != "accepted":
        raise AppError(
            code="relationship_revoked",
            message="This family connection is no longer active.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    validated = validate_voice_message_audio(audio_bytes, settings)
    message_id = str(uuid4())
    storage_key = f"{message_id}.{validated.extension}"

    storage.put(storage_key, validated.data)
    try:
        msg = FamilyVoiceMessage(
            id=message_id,
            relationship_id=rel.id,
            sender_user_id=sender_user_id,
            recipient_user_id=rel.elderly_user_id,
            storage_key=storage_key,
            content_type=validated.content_type,
            file_size_bytes=len(validated.data),
            duration_seconds=validated.duration_seconds,
            status="sent",
            idempotency_key=cleaned_key,
            created_at=_utcnow(),
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        try:
            record_activity_event(
                db=db,
                elderly_user_id=rel.elderly_user_id,
                relationship_id=rel.id,
                action_type="voice_message_sent",
                source="son",
                status_value="completed",
                summary_text="Son sent a genuine voice message.",
                understood_intent="send_voice_message",
            )
        except Exception:
            pass
        return msg, False
    except Exception:
        db.rollback()
        storage.delete(storage_key)
        raise


def list_received_messages(
    db: Session,
    recipient_user_id: str,
    unread_only: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[FamilyVoiceMessage], int, int]:
    """List received messages for the mother (newest-first) + unread count."""
    base_cond = [FamilyVoiceMessage.recipient_user_id == recipient_user_id]
    unread_count = db.scalar(
        select(func.count(FamilyVoiceMessage.id)).where(
            *base_cond,
            FamilyVoiceMessage.status != "played",
        )
    ) or 0

    conditions = list(base_cond)
    if unread_only:
        conditions.append(FamilyVoiceMessage.status != "played")

    total = db.scalar(select(func.count(FamilyVoiceMessage.id)).where(*conditions)) or 0
    stmt = (
        select(FamilyVoiceMessage)
        .where(*conditions)
        .order_by(FamilyVoiceMessage.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all()), int(total), int(unread_count)


def _get_message_for_user(
    db: Session,
    message_id: str,
    user_id: str,
    recipient_only: bool = False,
) -> FamilyVoiceMessage:
    """Fetch a message strictly enforcing ownership without leaking existence (404)."""
    msg = db.get(FamilyVoiceMessage, message_id)
    if msg is None:
        raise AppError(
            code="voice_message_not_found",
            message="Voice message not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if recipient_only:
        if msg.recipient_user_id != user_id:
            raise AppError(
                code="voice_message_not_found",
                message="Voice message not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
    elif msg.recipient_user_id != user_id and msg.sender_user_id != user_id:
        raise AppError(
            code="voice_message_not_found",
            message="Voice message not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return msg


def get_message_metadata(
    db: Session,
    message_id: str,
    user_id: str,
) -> FamilyVoiceMessage:
    """Return metadata for recipient or sender; mark sent->delivered only on recipient read."""
    msg = _get_message_for_user(db, message_id, user_id, recipient_only=False)
    if msg.recipient_user_id == user_id and msg.status == "sent":
        msg.status = "delivered"
        msg.delivered_at = _utcnow()
        db.commit()
        db.refresh(msg)
    return msg


def list_sent_messages(
    db: Session,
    sender_user_id: str,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[FamilyVoiceMessage], int, int, int]:
    """List voice messages sent by the son (newest-first) + unplayed/played counts."""
    base_cond = [FamilyVoiceMessage.sender_user_id == sender_user_id]
    total = db.scalar(select(func.count(FamilyVoiceMessage.id)).where(*base_cond)) or 0
    played_count = db.scalar(
        select(func.count(FamilyVoiceMessage.id)).where(
            *base_cond,
            FamilyVoiceMessage.status == "played",
        )
    ) or 0
    unplayed_count = max(0, int(total) - int(played_count))

    stmt = (
        select(FamilyVoiceMessage)
        .where(*base_cond)
        .order_by(FamilyVoiceMessage.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all()), int(total), unplayed_count, int(played_count)


def list_user_relationships(
    db: Session,
    user_id: str,
) -> list[FamilyRelationshipSummary]:
    """Return active (accepted) family relationships involving the active user."""
    stmt = select(FamilyRelationship).where(
        FamilyRelationship.status == "accepted",
        (FamilyRelationship.caregiver_user_id == user_id)
        | (FamilyRelationship.elderly_user_id == user_id),
    )
    rels = list(db.scalars(stmt).all())
    results: list[FamilyRelationshipSummary] = []
    for rel in rels:
        elderly = db.get(User, rel.elderly_user_id)
        caregiver = db.get(User, rel.caregiver_user_id)
        results.append(
            FamilyRelationshipSummary(
                id=rel.id,
                elderly_user_id=rel.elderly_user_id,
                elderly_name=elderly.name if elderly else "Mother",
                caregiver_user_id=rel.caregiver_user_id,
                caregiver_name=caregiver.name if caregiver else "Family",
                relationship_label=rel.relationship_label,
                is_primary_contact=rel.is_primary_contact,
            )
        )
    return results


def get_message_audio(
    db: Session,
    storage: AudioStorage,
    message_id: str,
    user_id: str,
) -> tuple[FamilyVoiceMessage, bytes]:
    """Retrieve original audio bytes for the recipient (mother) or sender (son).

    Transitions sent -> delivered ONLY when the intended recipient retrieves it.
    NEVER marks played automatically. Strangers receive 404.
    """
    msg = _get_message_for_user(db, message_id, user_id, recipient_only=False)
    audio_bytes = storage.get(msg.storage_key)
    if msg.recipient_user_id == user_id and msg.status == "sent":
        msg.status = "delivered"
        msg.delivered_at = _utcnow()
        db.commit()
        db.refresh(msg)
    return msg, audio_bytes


def acknowledge_message_played(
    db: Session,
    message_id: str,
    recipient_user_id: str,
) -> FamilyVoiceMessage:
    """Explicitly mark a message as played by its intended recipient (idempotent)."""
    msg = _get_message_for_user(db, message_id, recipient_user_id, recipient_only=True)
    if msg.status != "played":
        now = _utcnow()
        if msg.delivered_at is None:
            msg.delivered_at = now
        msg.status = "played"
        msg.played_at = now
        db.commit()
        db.refresh(msg)
        try:
            record_activity_event(
                db=db,
                elderly_user_id=msg.recipient_user_id,
                relationship_id=msg.relationship_id,
                action_type="voice_message_played",
                source="mother",
                status_value="completed",
                summary_text="Mother listened to a voice message from her son.",
                understood_intent="play_voice_message",
            )
        except Exception:
            pass
    return msg
