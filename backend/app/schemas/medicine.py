"""Schemas for Stage 9A medicine reminders, timezone-aware occurrences, and responses."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ReminderScheduleType = Literal["daily", "weekdays", "once"]
ReminderStatus = Literal[
    "pending_confirmation",
    "active",
    "paused",
    "completed",
    "cancelled",
]
OccurrenceStatus = Literal[
    "scheduled",
    "notification_sent",
    "acknowledged_taken",
    "snoozed",
    "skipped",
    "missed",
    "failed",
]
OccurrenceResponseType = Literal["taken", "snooze", "skip"]


class MedicineReminderCreateRequest(BaseModel):
    """Mother-owned reminder creation (stays pending_confirmation unless confirmed=true)."""

    title: str = Field(min_length=1, max_length=160)
    medicine_name: str | None = Field(default=None, max_length=160)
    schedule_type: ReminderScheduleType = "daily"
    scheduled_local_time: str = Field(
        pattern=r"^\d{2}:\d{2}$",
        description="Local time in 24-hour HH:MM format.",
    )
    timezone: str = Field(
        min_length=1,
        max_length=64,
        description="Explicit IANA timezone (e.g., Asia/Kolkata, UTC).",
    )
    recurrence_days: list[int] | None = Field(
        default=None,
        description="0=Monday .. 6=Sunday (used when schedule_type='weekdays').",
    )
    start_date: str = Field(
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="YYYY-MM-DD start date in user's local timezone.",
    )
    end_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    user_provided_instructions: str | None = Field(default=None, max_length=500)
    confirm_immediately: bool = False


class MedicineReminderUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    medicine_name: str | None = Field(default=None, max_length=160)
    scheduled_local_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    user_provided_instructions: str | None = Field(default=None, max_length=500)


class MedicineOccurrenceRespondRequest(BaseModel):
    response_type: OccurrenceResponseType
    snooze_minutes: int = Field(default=15, ge=5, le=120)
    idempotency_key: str | None = Field(default=None, max_length=128)


class MedicineReminderOccurrenceResponse(BaseModel):
    id: str
    reminder_id: str
    scheduled_at_utc: datetime
    local_timezone: str
    status: OccurrenceStatus
    delivered_at: datetime | None = None
    responded_at: datetime | None = None
    response_type: str | None = None
    snoozed_until: datetime | None = None
    notification_id: str | None = None


class MedicineReminderResponse(BaseModel):
    id: str
    title: str
    medicine_name: str | None = None
    schedule_type: ReminderScheduleType
    scheduled_local_time: str
    timezone: str
    recurrence_days: str | None = None
    start_date: str
    end_date: str | None = None
    user_provided_instructions: str | None = None
    status: ReminderStatus
    confirmed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    upcoming_occurrences: list[MedicineReminderOccurrenceResponse] = Field(
        default_factory=list
    )


class MedicineReminderListResponse(BaseModel):
    items: list[MedicineReminderResponse]
    total: int
    limit: int
    offset: int


class MedicineOccurrenceListResponse(BaseModel):
    items: list[MedicineReminderOccurrenceResponse]
    total: int
