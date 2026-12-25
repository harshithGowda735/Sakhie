"""Schemas for structured personal memory and user consent preferences."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MemoryCategory = Literal["people", "preferences", "routines", "important_facts"]


class ExtractedMemoryCandidate(BaseModel):
    """Validated candidate produced by the memory extractor."""

    category: MemoryCategory
    key: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_text: str = Field(min_length=1, max_length=500)
    needs_confirmation: bool = Field(default=False)


class MemoryResponse(BaseModel):
    """Public representation of a stored personal memory."""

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
    """Paginated list of personal memories."""

    items: list[MemoryResponse]
    total: int
    limit: int
    offset: int


class MemoryUpdateRequest(BaseModel):
    """User-initiated correction/update of an existing personal memory."""

    category: MemoryCategory | None = None
    key: str | None = Field(default=None, min_length=1, max_length=120)
    value: str | None = Field(default=None, min_length=1, max_length=500)


class MemoryPreferenceResponse(BaseModel):
    """Per-user memory collection consent preference."""

    user_id: str
    memory_enabled: bool
    updated_at: datetime


class MemoryPreferenceUpdateRequest(BaseModel):
    """Enable or disable future automatic personal memory collection."""

    memory_enabled: bool
