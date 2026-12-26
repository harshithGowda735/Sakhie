"""Schemas for Stage 9B son-managed family reminders and mother device sync."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

FamilyReminderCategory = Literal["meal", "medicine", "activity", "custom"]
FamilyReminderScheduleType = Literal["daily", "weekdays", "once"]
FamilyReminderStatus = Literal["active", "paused", "cancelled"]
FamilyOccurrenceStatus = Literal[
    "scheduled",
    "synchronized_to_device",
    "due",
    "notification_displayed",
    "speech_started",
    "speech_completed",
    "delivery_failed",
    "acknowledged",
    "missed",
    "cancelled",
]


class FamilyReminderCreateRequest(BaseModel):
    relationship_id: str
    title: str = Field(min_length=1, max_length=160)
    category: FamilyReminderCategory = "custom"
    spoken_message: str = Field(
        min_length=2,
        max_length=300,
        description="Natural warm message Sakhie speaks (must NOT mention the creator).",
    )
    schedule_type: FamilyReminderScheduleType = "daily"
    scheduled_local_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    timezone: str = Field(default="UTC", min_length=1, max_length=64)
    recurrence_days: list[int] | None = None
    start_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class FamilyReminderUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    category: FamilyReminderCategory | None = None
    spoken_message: str | None = Field(default=None, min_length=2, max_length=300)
    scheduled_local_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    recurrence_days: list[int] | None = None
    end_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class FamilyReminderOccurrenceResponse(BaseModel):
    id: str
    reminder_id: str
    reminder_version: int
    scheduled_at_utc: datetime
    local_timezone: str
    spoken_message_snapshot: str
    status: FamilyOccurrenceStatus
    synced_at: datetime | None = None
    notification_displayed_at: datetime | None = None
    speech_started_at: datetime | None = None
    speech_completed_at: datetime | None = None
    acknowledged_at: datetime | None = None
    error_message: str | None = None


class FamilyReminderResponse(BaseModel):
    id: str
    relationship_id: str
    title: str
    category: FamilyReminderCategory
    spoken_message: str
    schedule_type: FamilyReminderScheduleType
    scheduled_local_time: str
    timezone: str
    recurrence_days: str | None = None
    start_date: str
    end_date: str | None = None
    status: FamilyReminderStatus
    version: int
    created_at: datetime
    updated_at: datetime
    upcoming_occurrences: list[FamilyReminderOccurrenceResponse] = Field(
        default_factory=list
    )


class FamilyReminderListResponse(BaseModel):
    items: list[FamilyReminderResponse]
    total: int


class DeviceOccurrenceSyncItem(BaseModel):
    occurrence_id: str
    reminder_id: str
    reminder_version: int
    title: str
    category: FamilyReminderCategory
    spoken_message: str
    scheduled_at_utc: datetime
    local_timezone: str
    status: FamilyOccurrenceStatus


class DeviceReminderSyncResponse(BaseModel):
    items: list[DeviceOccurrenceSyncItem]
    cancelled_occurrence_ids: list[str]
    server_time_utc: datetime


class DeviceOccurrenceStatusUpdate(BaseModel):
    status: Literal[
        "synchronized_to_device",
        "notification_displayed",
        "speech_started",
        "speech_completed",
        "delivery_failed",
        "acknowledged",
        "missed",
    ]
    error_message: str | None = Field(default=None, max_length=500)
    idempotency_key: str | None = Field(default=None, max_length=128)
