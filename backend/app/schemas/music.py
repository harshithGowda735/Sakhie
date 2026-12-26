"""Schemas for Stage 8A music intent proposals, action delivery, and execution ack."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

MusicIntentType = Literal[
    "PLAY_SONG",
    "PLAY_MUSIC_CATEGORY",
    "PLAY_ARTIST",
    "PAUSE_MUSIC",
    "RESUME_MUSIC",
    "STOP_MUSIC",
    "NEXT_TRACK",
    "PREVIOUS_TRACK",
    "ADJUST_VOLUME",
    "UNKNOWN_MUSIC_REQUEST",
]

MusicActionStatus = Literal[
    "requested",
    "awaiting_clarification",
    "queued",
    "executing",
    "completed",
    "failed",
    "cancelled",
]


class MusicActionParameters(BaseModel):
    """Structured parameters extracted from the mother's natural speech."""

    song_title: str | None = None
    artist: str | None = None
    language: str | None = None
    category: str | None = None
    devotional: bool = False
    volume_direction: Literal["up", "down"] | None = None
    volume_delta: int | None = None
    source: str = "device_mediastore"


class MusicActionPayload(BaseModel):
    """Validated action proposal attached to VoiceAudioTurnResponse and API listings."""

    id: str
    intent: MusicIntentType
    parameters: MusicActionParameters
    status: MusicActionStatus
    source_utterance: str
    session_id: str | None = None
    selected_track_title: str | None = None
    selected_track_artist: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class MusicActionListResponse(BaseModel):
    """Paginated list of music actions."""

    items: list[MusicActionPayload]
    total: int
    limit: int
    offset: int


class MusicActionAckRequest(BaseModel):
    """Actual execution result reported by the mother's Android device."""

    status: Literal[
        "executing",
        "completed",
        "failed",
        "cancelled",
        "awaiting_clarification",
    ]
    selected_track_title: str | None = Field(default=None, max_length=255)
    selected_track_artist: str | None = Field(default=None, max_length=255)
    error_code: str | None = Field(default=None, max_length=64)
    error_message: str | None = Field(default=None, max_length=500)
