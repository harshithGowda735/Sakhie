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


class SentVoiceMessageListResponse(BaseModel):
    """Paginated list of voice messages sent by the son."""

    items: list[FamilyVoiceMessageResponse]
    total: int
    unplayed_count: int
    played_count: int
    limit: int
    offset: int


class FamilyRelationshipSummary(BaseModel):
    """Authorized relationship summary connecting the son and his mother."""

    id: str
    elderly_user_id: str
    elderly_name: str
    caregiver_user_id: str
    caregiver_name: str
    relationship_label: str
    is_primary_contact: bool


class FamilyRelationshipListResponse(BaseModel):
    """List of family relationships for the active user."""

    items: list[FamilyRelationshipSummary]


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
