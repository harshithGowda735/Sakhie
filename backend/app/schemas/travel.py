"""Schemas for Stage 8B travel discovery, fare estimates, and safe booking workflow."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TravelIntentType = Literal[
    "FIND_RIDE",
    "FIND_AUTO",
    "FIND_CAB",
    "GET_FARE_ESTIMATE",
    "GET_ROUTE",
    "GET_TRAVEL_TIME",
    "BOOK_RIDE",
    "CHECK_BOOKING_STATUS",
    "CANCEL_RIDE",
    "MODIFY_DESTINATION",
    "UNKNOWN_TRAVEL_REQUEST",
]

TravelActionStatus = Literal[
    "requested",
    "awaiting_clarification",
    "discovering",
    "options_available",
    "awaiting_confirmation",
    "booking",
    "confirmed",
    "cancellation_pending",
    "cancelled",
    "failed",
    "expired",
]


class TravelSearchRequest(BaseModel):
    """Explicit travel discovery request (never books a ride)."""

    pickup_location: str | None = Field(default=None, max_length=255)
    destination: str = Field(min_length=2, max_length=255)
    vehicle_category: Literal["auto", "cab", "any"] = "auto"
    session_id: str | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)


class TravelQuoteRequest(BaseModel):
    """Refresh/request a fare quote for an existing travel action."""

    pickup_location: str | None = Field(default=None, max_length=255)
    destination: str | None = Field(default=None, max_length=255)
    vehicle_category: Literal["auto", "cab"] | None = None


class TravelConfirmRequest(BaseModel):
    """Mother's explicit confirmation of pickup, destination, and quoted/estimated fare."""

    confirmed_fare: float | None = None
    confirmed_destination: str | None = Field(default=None, max_length=255)
    confirmed_pickup: str | None = Field(default=None, max_length=255)


class TravelActionResponse(BaseModel):
    """Public representation of a travel action (never exposes provider credentials)."""

    id: str
    action_type: TravelIntentType
    status: TravelActionStatus
    source_utterance: str
    pickup_location: str | None = None
    destination: str | None = None
    provider: str | None = None
    vehicle_category: str | None = None
    fare_source: str | None = None
    estimated_fare: float | None = None
    quoted_fare: float | None = None
    currency: str = "INR"
    estimated_duration_minutes: int | None = None
    distance_km: float | None = None
    quote_expires_at: datetime | None = None
    provider_booking_id: str | None = None
    confirmation_timestamp: datetime | None = None
    booking_timestamp: datetime | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class TravelActionListResponse(BaseModel):
    items: list[TravelActionResponse]
    total: int
    limit: int
    offset: int
