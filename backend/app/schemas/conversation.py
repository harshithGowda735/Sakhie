"""Schemas for persistent conversation sessions and messages."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.voice import SupportedLanguage

SessionStatus = Literal["active", "ended"]


class ConversationSessionCreateRequest(BaseModel):
    """Create a new conversation session for the active user."""

    language_code: SupportedLanguage = Field(default="hi-IN")
    device_id: str | None = Field(default=None)


class ConversationSessionResponse(BaseModel):
    """Public representation of a conversation session."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str | None
    device_id: str | None
    language_code: str
    status: str
    is_mock: bool
    started_at: datetime
    last_activity_at: datetime
    ended_at: datetime | None


class ConversationSessionListResponse(BaseModel):
    """Paginated list of conversation sessions."""

    items: list[ConversationSessionResponse]
    total: int
    limit: int
    offset: int


class ConversationMessageResponse(BaseModel):
    """Public representation of a persisted conversation message/event."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    event_type: str
    role: str | None
    summary_text: str
    language_code: str
    sequence_number: int | None
    is_mock: bool
    created_at: datetime


class ConversationMessageListResponse(BaseModel):
    """Paginated list of messages within a conversation session."""

    session_id: str
    items: list[ConversationMessageResponse]
    total: int
    limit: int
    offset: int
