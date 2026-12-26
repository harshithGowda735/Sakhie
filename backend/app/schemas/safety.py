"""Schemas for Stage 10A trusted contacts, help requests, and safety events."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ContactType = Literal["family", "neighbor", "doctor", "caregiver", "other"]
HelpIntentType = Literal[
    "REQUEST_HELP",
    "CALL_SON",
    "CALL_TRUSTED_CONTACT",
    "EMERGENCY_REQUEST",
    "CANCEL_HELP_REQUEST",
    "UNKNOWN_HELP_REQUEST",
]
HelpRequestStatus = Literal[
    "help_requested",
    "clarifying",
    "awaiting_confirmation",
    "contact_selected",
    "initiating_contact",
    "contact_attempted",
    "contact_connected",
    "cancelled",
    "failed",
]


class TrustedContactCreateRequest(BaseModel):
    relationship_id: str
    contact_name: str = Field(min_length=1, max_length=120)
    relationship_label: str = Field(min_length=1, max_length=64)
    phone_number: str = Field(min_length=7, max_length=24)
    priority: int = Field(default=1, ge=1, le=20)
    contact_type: ContactType = "family"


class TrustedContactUpdateRequest(BaseModel):
    contact_name: str | None = Field(default=None, min_length=1, max_length=120)
    relationship_label: str | None = Field(default=None, min_length=1, max_length=64)
    phone_number: str | None = Field(default=None, min_length=7, max_length=24)
    priority: int | None = Field(default=None, ge=1, le=20)
    contact_type: ContactType | None = None
    is_active: bool | None = None


class TrustedContactResponse(BaseModel):
    id: str
    relationship_id: str
    contact_name: str
    relationship_label: str
    phone_number: str
    priority: int
    contact_type: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TrustedContactListResponse(BaseModel):
    items: list[TrustedContactResponse]
    total: int


class HelpRequestCreateRequest(BaseModel):
    intent: HelpIntentType = "REQUEST_HELP"
    source_utterance: str = Field(min_length=1, max_length=500)
    selected_contact_id: str | None = None
    is_urgent: bool = False
    session_id: str | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)


class HelpRequestEventPayload(BaseModel):
    event_type: Literal[
        "dialer_opened",
        "contact_attempted",
        "contact_connected",
        "failed",
    ]
    details: str | None = Field(default=None, max_length=300)


class EmergencyEventResponse(BaseModel):
    id: str
    help_request_id: str
    event_type: str
    details: str | None = None
    created_at: datetime


class HelpRequestResponse(BaseModel):
    id: str
    intent: str
    is_urgent: bool
    status: str
    source_utterance: str
    selected_contact_id: str | None = None
    alert_delivery_status: str
    confirmed_at: datetime | None = None
    cancelled_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    events: list[EmergencyEventResponse] = Field(default_factory=list)


class HelpRequestListResponse(BaseModel):
    items: list[HelpRequestResponse]
    total: int
