"""Schemas for authorized family conversation history, activity timeline, and payment requests."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ActivitySource = Literal["mother", "son", "sakhie"]
ActivityStatus = Literal[
    "requested",
    "accepted",
    "completed",
    "failed",
    "awaiting_approval",
    "rejected",
    "cancelled",
]
PaymentRequestStatus = Literal[
    "pending_review",
    "approved_for_future",
    "rejected",
    "cancelled",
]
PaymentDecision = Literal["approved_for_future", "rejected", "cancelled"]


class FamilyConversationMessage(BaseModel):
    """Single message inside a mother's conversation session."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str | None
    event_type: str
    text: str
    language_code: str
    is_mock: bool
    audio_retained: bool = Field(
        default=False,
        description="False when raw voice-turn audio was not retained by the backend.",
    )
    created_at: datetime


class FamilyActivityEventResponse(BaseModel):
    """Traceable family activity event linked to a verified relationship."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    relationship_id: str
    elderly_user_id: str
    session_id: str | None
    event_id: str | None
    action_type: str
    source: ActivitySource
    status: ActivityStatus
    summary_text: str
    user_utterance: str | None
    understood_intent: str | None
    created_at: datetime


class FamilyActivityListResponse(BaseModel):
    """Paginated chronological family activity timeline."""

    items: list[FamilyActivityEventResponse]
    total: int
    limit: int
    offset: int


class FamilyConversationSummary(BaseModel):
    """Summary of a mother's conversation session visible to her authorized son."""

    id: str
    elderly_user_id: str
    elderly_name: str
    language_code: str
    status: str
    is_mock: bool
    message_count: int
    latest_text: str | None
    audio_retained: bool = False
    started_at: datetime
    last_activity_at: datetime
    ended_at: datetime | None


class FamilyConversationListResponse(BaseModel):
    """Paginated chronological list of authorized mother conversations."""

    items: list[FamilyConversationSummary]
    total: int
    limit: int
    offset: int


class FamilyConversationDetailResponse(BaseModel):
    """Full chronological transcript + linked activities for a single session."""

    id: str
    elderly_user_id: str
    elderly_name: str
    language_code: str
    status: str
    is_mock: bool
    audio_retained: bool = False
    audio_note: str = (
        "Voice-turn audio is not retained in Stage 6. "
        "Only transcripts and genuine family voice messages are stored."
    )
    started_at: datetime
    last_activity_at: datetime
    ended_at: datetime | None
    messages: list[FamilyConversationMessage]
    activities: list[FamilyActivityEventResponse]


class PaymentRequestResponse(BaseModel):
    """Tracked payment request awaiting or completed human review (never executed)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    relationship_id: str
    elderly_user_id: str
    session_id: str | None
    activity_event_id: str | None
    source_utterance: str
    payee_or_description: str
    amount_text: str | None
    status: PaymentRequestStatus
    reviewed_by_user_id: str | None
    reviewed_at: datetime | None
    decision_note: str | None
    execution_note: str | None
    payment_executed: bool = Field(
        default=False,
        description="Always false in Stage 6. No financial transactions are executed.",
    )
    created_at: datetime
    updated_at: datetime


class PaymentRequestListResponse(BaseModel):
    """Paginated list of payment requests for the authorized family."""

    items: list[PaymentRequestResponse]
    total: int
    pending_count: int
    limit: int
    offset: int


class PaymentRequestDecisionPayload(BaseModel):
    """Caregiver review decision (strictly records status; executes NO payment)."""

    decision: PaymentDecision
    note: str | None = Field(default=None, max_length=500)
