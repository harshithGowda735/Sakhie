"""Schemas for relationship-aware personal memory, confirmation, and consent."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MemoryCategory = Literal[
    "son_and_family",
    "shared_memories",
    "communication_preferences",
    "emotional_context",
    "people",
    "preferences",
    "routines",
    "important_facts",
]

PendingMemoryStatus = Literal["pending", "confirmed", "rejected", "expired"]


class ExtractedMemoryCandidate(BaseModel):
    """Validated candidate produced by the relationship-aware memory extractor."""

    category: MemoryCategory
    key: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_text: str = Field(min_length=1, max_length=500)
    needs_confirmation: bool = Field(default=False)
    prompt_text: str | None = Field(default=None, max_length=500)


class MemoryResponse(BaseModel):
    """Public representation of a confirmed active personal memory."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    category: str
    key: str
    value: str
    source_session_id: str | None
    source_event_id: str | None
    evidence_text: str | None
    confidence: float
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_accessed_at: datetime | None


class MemoryListResponse(BaseModel):
    """Paginated list of confirmed personal memories."""

    items: list[MemoryResponse]
    total: int
    limit: int
    offset: int


class MemoryUpdateRequest(BaseModel):
    """User-initiated correction/update of an existing confirmed memory."""

    category: MemoryCategory | None = None
    key: str | None = Field(default=None, min_length=1, max_length=120)
    value: str | None = Field(default=None, min_length=1, max_length=500)


class PendingMemoryResponse(BaseModel):
    """Public representation of a memory candidate awaiting confirmation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    category: str
    key: str
    value: str
    evidence_text: str | None
    prompt_text: str | None
    confidence: float
    status: str
    source_session_id: str | None
    source_event_id: str | None
    confirmed_memory_id: str | None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    resolved_at: datetime | None


class PendingMemoryListResponse(BaseModel):
    """Paginated list of pending memory confirmation candidates."""

    items: list[PendingMemoryResponse]
    total: int
    limit: int
    offset: int


class PendingMemoryEditRequest(BaseModel):
    """Edit a pending memory candidate before confirming it."""

    category: MemoryCategory | None = None
    key: str | None = Field(default=None, min_length=1, max_length=120)
    value: str | None = Field(default=None, min_length=1, max_length=500)


class PendingMemoryConfirmResponse(BaseModel):
    """Result of confirming a pending memory candidate."""

    pending: PendingMemoryResponse
    memory: MemoryResponse


class MemoryPreferenceResponse(BaseModel):
    """Per-user memory collection consent preference."""

    user_id: str
    memory_enabled: bool
    updated_at: datetime


class MemoryPreferenceUpdateRequest(BaseModel):
    """Enable or disable future automatic personal memory collection."""

    memory_enabled: bool
