"""Authorized API routes for genuine son-to-mother family voice messages."""

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import require_dev_user_id
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.family_message import (
    FamilyRelationshipListResponse,
    FamilyVoiceMessageListResponse,
    FamilyVoiceMessageResponse,
    SentVoiceMessageListResponse,
)
from app.services.audio_storage import AudioStorage, LocalAudioStorage
from app.services.family_message_service import (
    acknowledge_message_played,
    create_voice_message,
    get_message_audio,
    get_message_metadata,
    list_received_messages,
    list_sent_messages,
    list_user_relationships,
    to_message_response,
)

router = APIRouter(prefix="/family", tags=["family-messages"])


@router.get("/relationships", response_model=FamilyRelationshipListResponse)
def get_family_relationships(
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyRelationshipListResponse:
    """List authorized family relationships for the active user."""
    items = list_user_relationships(db=db, user_id=user_id)
    return FamilyRelationshipListResponse(items=items)


def get_audio_storage(settings: Settings = Depends(get_settings)) -> AudioStorage:
    """Provide the configured audio storage backend (local dev volume by default)."""
    return LocalAudioStorage(root_dir=settings.voice_message_storage_dir)


@router.post(
    "/messages",
    response_model=FamilyVoiceMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_family_voice_message(
    response: Response,
    audio: UploadFile = File(..., description="Genuine audio recording from the son."),
    relationship_id: str = Form(..., description="Authorized family relationship ID."),
    idempotency_key: str | None = Form(
        default=None,
        description="Optional idempotency key to prevent duplicate uploads.",
    ),
    sender_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    storage: AudioStorage = Depends(get_audio_storage),
) -> FamilyVoiceMessageResponse:
    """Upload and preserve a genuine voice recording for the mother."""
    raw_bytes = await audio.read()
    msg, replayed = create_voice_message(
        db=db,
        storage=storage,
        settings=settings,
        sender_user_id=sender_user_id,
        relationship_id=relationship_id,
        audio_bytes=raw_bytes,
        idempotency_key=idempotency_key,
    )
    if replayed:
        response.status_code = status.HTTP_200_OK
    return to_message_response(msg)


@router.get("/messages", response_model=FamilyVoiceMessageListResponse)
def get_family_voice_messages(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    recipient_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyVoiceMessageListResponse:
    """List received family voice messages for the mother (newest-first)."""
    items, total, unread_count = list_received_messages(
        db=db,
        recipient_user_id=recipient_user_id,
        unread_only=unread_only,
        limit=limit,
        offset=offset,
    )
    return FamilyVoiceMessageListResponse(
        items=[to_message_response(m) for m in items],
        total=total,
        unread_count=unread_count,
        limit=limit,
        offset=offset,
    )


@router.get("/messages/sent", response_model=SentVoiceMessageListResponse)
def get_sent_family_voice_messages(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    sender_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> SentVoiceMessageListResponse:
    """List voice messages sent by the son (newest-first) with played/unplayed counts."""
    items, total, unplayed_count, played_count = list_sent_messages(
        db=db,
        sender_user_id=sender_user_id,
        limit=limit,
        offset=offset,
    )
    return SentVoiceMessageListResponse(
        items=[to_message_response(m) for m in items],
        total=total,
        unplayed_count=unplayed_count,
        played_count=played_count,
        limit=limit,
        offset=offset,
    )


@router.get("/messages/{message_id}", response_model=FamilyVoiceMessageResponse)
def get_family_voice_message(
    message_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyVoiceMessageResponse:
    """Retrieve metadata for an authorized message (does NOT mark as played)."""
    msg = get_message_metadata(db=db, message_id=message_id, user_id=user_id)
    return to_message_response(msg)


@router.get("/messages/{message_id}/audio")
def stream_family_voice_message_audio(
    message_id: str,
    user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
    storage: AudioStorage = Depends(get_audio_storage),
) -> Response:
    """Stream the original preserved audio recording to its recipient (mother) or sender (son).

    Transitions sent -> delivered ONLY for the recipient; never marks played automatically.
    """
    msg, audio_bytes = get_message_audio(
        db=db,
        storage=storage,
        message_id=message_id,
        user_id=user_id,
    )
    return Response(
        content=audio_bytes,
        media_type=msg.content_type,
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": "inline",
            "X-Voice-Message-Status": msg.status,
        },
    )


@router.post("/messages/{message_id}/played", response_model=FamilyVoiceMessageResponse)
def mark_family_voice_message_played(
    message_id: str,
    recipient_user_id: str = Depends(require_dev_user_id),
    db: Session = Depends(get_db),
) -> FamilyVoiceMessageResponse:
    """Explicitly acknowledge successful playback by the intended mother."""
    msg = acknowledge_message_played(
        db=db,
        message_id=message_id,
        recipient_user_id=recipient_user_id,
    )
    return to_message_response(msg)
