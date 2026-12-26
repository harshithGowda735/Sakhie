"""Schemas for genuine son-to-mother family voice messages."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

VoiceMessageStatus = Literal["sent", "delivered", "played"]


class FamilyVoiceMessageResponse(BaseModel):
    """Public metadata for a genuine voice message (never exposes storage paths)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    relationship_id: str
    sender_user_id: str
    recipient_user_id: str
    content_type: str
    file_size_bytes: int
    duration_seconds: float | None
    status: VoiceMessageStatus
    audio_endpoint: str = Field(
        description="Authorized relative endpoint to stream original recording."
    )
    created_at: datetime
    delivered_at: datetime | None
    played_at: datetime | None


class FamilyVoiceMessageListResponse(BaseModel):
    """Paginated list of family voice messages for the recipient."""

    items: list[FamilyVoiceMessageResponse]
    total: int
    unread_count: int
    limit: int
    offset: int


class FamilyMessageNotification(BaseModel):
    """Reference attached to a voice-turn response when a genuine message is available.

    Keeps Sakhie's own TTS announcement strictly separate from the son's original audio.
    """

    available: bool
    unread_count: int
    message_id: str | None = None
    sender_user_id: str | None = None
    sender_name: str | None = None
    audio_endpoint: str | None = None
    duration_seconds: float | None = None
    status: VoiceMessageStatus | None = None
