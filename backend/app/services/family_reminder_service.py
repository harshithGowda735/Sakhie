"""Son-managed family reminder service with natural-speech validation and phone sync.

CORE PRODUCT RULE:
- ONLY the connected, authorized SON (caregiver) creates/edits/pauses/resumes/cancels reminders.
- The MOTHER (elderly) is purely the recipient; Sakhie speaks the reminder warmly
  and NEVER mentions the reminder creator ("your son asked me to remind you").
"""

from datetime import date, datetime, time, timedelta, timezone
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import (
    FamilyRelationship,
    FamilyReminder,
    FamilyReminderOccurrence,
    User,
)
from app.schemas.family_reminders import (
    DeviceOccurrenceStatusUpdate,
    DeviceOccurrenceSyncItem,
    DeviceReminderSyncResponse,
    FamilyReminderCreateRequest,
    FamilyReminderOccurrenceResponse,
    FamilyReminderResponse,
    FamilyReminderUpdateRequest,
)

SCHEDULING_HORIZON_DAYS = 7

_CREATOR_LEAK_RE = re.compile(
    r"(your\s+son\s+(created|asked|scheduled|wants|set|told)"
    r"|created\s+by\s+your\s+son"
    r"|ai\s+assistant"
    r"|notification\s+has\s+arrived)",
    re.I,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _validate_tz(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name.strip())
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise AppError(
            code="invalid_timezone",
            message=f"Unsupported IANA timezone: '{tz_name}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc


def _parse_hhmm(hhmm: str) -> time:
    hh, mm = hhmm.split(":")
    h, m = int(hh), int(mm)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise AppError(
            code="invalid_time",
            message="Reminder time must be a valid HH:MM value.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return time(hour=h, minute=m)


def _validate_spoken_message(message: str) -> str:
    cleaned = message.strip()
    if len(cleaned) < 2:
        raise AppError(
            code="invalid_spoken_message",
            message="Spoken message must be at least 2 characters.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if _CREATOR_LEAK_RE.search(cleaned):
        raise AppError(
            code="unnatural_spoken_message",
            message=(
                "Spoken reminders should sound warm and natural without mentioning "
                "who created them or saying 'AI assistant'."
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    return cleaned


def _require_son_relationship(
    db: Session, son_user_id: str, relationship_id: str
) -> FamilyRelationship:
    son = db.get(User, son_user_id)
    if son is None or son.role != "caregiver":
        raise AppError(
            code="forbidden_role",
            message="Only a connected caregiver (son) can manage family reminders.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None or rel.caregiver_user_id != son_user_id:
        raise AppError(
            code="relationship_not_found",
            message="Authorized family relationship not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if rel.status != "accepted":
        raise AppError(
            code="relationship_not_active",
            message="Cannot manage reminders for a revoked family connection.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return rel


def _generate_occurrences(
    db: Session,
    reminder: FamilyReminder,
    *,
    horizon_days: int = SCHEDULING_HORIZON_DAYS,
) -> None:
    if reminder.status != "active":
        return
    tz = _validate_tz(reminder.timezone)
    local_t = _parse_hhmm(reminder.scheduled_local_time)
    start_d = date.fromisoformat(reminder.start_date)
    end_d = date.fromisoformat(reminder.end_date) if reminder.end_date else None
    today_local = datetime.now(tz).date()
    base_d = max(start_d, today_local)

    allowed_days: set[int] | None = None
    if reminder.schedule_type == "weekdays" and reminder.recurrence_days:
        allowed_days = {
            int(p.strip()) for p in reminder.recurrence_days.split(",") if p.strip().isdigit()
        }

    days_to_check = 1 if reminder.schedule_type == "once" else horizon_days
    for offset in range(days_to_check):
        d = base_d + timedelta(days=offset)
        if end_d and d > end_d:
            break
        if allowed_days is not None and d.weekday() not in allowed_days:
            continue
        utc_dt = datetime.combine(d, local_t, tzinfo=tz).astimezone(timezone.utc)
        existing = db.scalar(
            select(FamilyReminderOccurrence).where(
                FamilyReminderOccurrence.reminder_id == reminder.id,
                FamilyReminderOccurrence.scheduled_at_utc == utc_dt,
            )
        )
        if existing is not None:
            if existing.status == "cancelled":
                existing.status = "scheduled"
                existing.reminder_version = reminder.version
                existing.spoken_message_snapshot = reminder.spoken_message
                existing.updated_at = _utcnow()
            continue
        db.add(
            FamilyReminderOccurrence(
                reminder_id=reminder.id,
                recipient_mother_id=reminder.recipient_mother_id,
                reminder_version=reminder.version,
                scheduled_at_utc=utc_dt,
                local_timezone=reminder.timezone,
                spoken_message_snapshot=reminder.spoken_message,
                status="scheduled",
            )
        )
    db.flush()


def _cancel_future_occurrences(db: Session, reminder: FamilyReminder) -> None:
    now = _utcnow()
    future = list(
        db.scalars(
            select(FamilyReminderOccurrence).where(
                FamilyReminderOccurrence.reminder_id == reminder.id,
                FamilyReminderOccurrence.scheduled_at_utc >= now - timedelta(minutes=5),
                FamilyReminderOccurrence.status.in_(
                    ("scheduled", "synchronized_to_device", "due")
                ),
            )
        ).all()
    )
    for occ in future:
        occ.status = "cancelled"
        occ.updated_at = now


def _to_occ_response(o: FamilyReminderOccurrence) -> FamilyReminderOccurrenceResponse:
    return FamilyReminderOccurrenceResponse(
        id=o.id,
        reminder_id=o.reminder_id,
        reminder_version=o.reminder_version,
        scheduled_at_utc=o.scheduled_at_utc,
        local_timezone=o.local_timezone,
        spoken_message_snapshot=o.spoken_message_snapshot,
        status=o.status,  # type: ignore[arg-type]
        synced_at=o.synced_at,
        notification_displayed_at=o.notification_displayed_at,
        speech_started_at=o.speech_started_at,
        speech_completed_at=o.speech_completed_at,
        acknowledged_at=o.acknowledged_at,
        error_message=o.error_message,
    )


def _to_response(db: Session, r: FamilyReminder) -> FamilyReminderResponse:
    occs = list(
        db.scalars(
            select(FamilyReminderOccurrence)
            .where(FamilyReminderOccurrence.reminder_id == r.id)
            .order_by(FamilyReminderOccurrence.scheduled_at_utc.asc())
            .limit(7)
        ).all()
    )
    return FamilyReminderResponse(
        id=r.id,
        relationship_id=r.relationship_id,
        title=r.title,
        category=r.category,  # type: ignore[arg-type]
        spoken_message=r.spoken_message,
        schedule_type=r.schedule_type,  # type: ignore[arg-type]
        scheduled_local_time=r.scheduled_local_time,
        timezone=r.timezone,
        recurrence_days=r.recurrence_days,
        start_date=r.start_date,
        end_date=r.end_date,
        status=r.status,  # type: ignore[arg-type]
        version=r.version,
        created_at=r.created_at,
        updated_at=r.updated_at,
        upcoming_occurrences=[_to_occ_response(o) for o in occs],
    )


def create_family_reminder(
    db: Session, *, son_user_id: str, payload: FamilyReminderCreateRequest
) -> FamilyReminderResponse:
    rel = _require_son_relationship(db, son_user_id, payload.relationship_id)
    _validate_tz(payload.timezone)
    _parse_hhmm(payload.scheduled_local_time)
    spoken = _validate_spoken_message(payload.spoken_message)

    rec_days = (
        ",".join(str(d) for d in sorted(set(payload.recurrence_days)))
        if payload.recurrence_days
        else None
    )
    now = _utcnow()
    rem = FamilyReminder(
        relationship_id=rel.id,
        created_by_son_id=son_user_id,
        recipient_mother_id=rel.elderly_user_id,
        title=payload.title.strip(),
        category=payload.category,
        spoken_message=spoken,
        schedule_type=payload.schedule_type,
        scheduled_local_time=payload.scheduled_local_time,
        timezone=payload.timezone.strip(),
        recurrence_days=rec_days,
        start_date=payload.start_date,
        end_date=payload.end_date,
        status="active",
        version=1,
        created_at=now,
        updated_at=now,
    )
    db.add(rem)
    db.flush()
    _generate_occurrences(db, rem)
    db.commit()
    db.refresh(rem)
    return _to_response(db, rem)


def list_son_family_reminders(
    db: Session, *, son_user_id: str
) -> list[FamilyReminderResponse]:
    son = db.get(User, son_user_id)
    if son is None or son.role != "caregiver":
        raise AppError(
            code="forbidden_role",
            message="Only a caregiver (son) can view managed family reminders.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    rels = list(
        db.scalars(
            select(FamilyRelationship).where(
                FamilyRelationship.caregiver_user_id == son_user_id,
                FamilyRelationship.status == "accepted",
            )
        ).all()
    )
    if not rels:
        return []
    rel_ids = [r.id for r in rels]
    rows = list(
        db.scalars(
            select(FamilyReminder)
            .where(FamilyReminder.relationship_id.in_(rel_ids))
            .order_by(FamilyReminder.created_at.desc())
        ).all()
    )
    return [_to_response(db, r) for r in rows]


def update_family_reminder(
    db: Session,
    *,
    son_user_id: str,
    reminder_id: str,
    payload: FamilyReminderUpdateRequest,
) -> FamilyReminderResponse:
    rem = db.get(FamilyReminder, reminder_id)
    if rem is None or rem.created_by_son_id != son_user_id:
        raise AppError(
            code="reminder_not_found",
            message="Family reminder not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _require_son_relationship(db, son_user_id, rem.relationship_id)

    if payload.title is not None:
        rem.title = payload.title.strip()
    if payload.category is not None:
        rem.category = payload.category
    if payload.spoken_message is not None:
        rem.spoken_message = _validate_spoken_message(payload.spoken_message)
    if payload.scheduled_local_time is not None:
        _parse_hhmm(payload.scheduled_local_time)
        rem.scheduled_local_time = payload.scheduled_local_time
    if payload.timezone is not None:
        _validate_tz(payload.timezone)
        rem.timezone = payload.timezone.strip()
    if payload.recurrence_days is not None:
        rem.recurrence_days = ",".join(str(d) for d in sorted(set(payload.recurrence_days)))
    if payload.end_date is not None:
        rem.end_date = payload.end_date

    # Bump version so Android cancels stale local WorkManager jobs and reschedules cleanly.
    rem.version += 1
    rem.updated_at = _utcnow()
    _cancel_future_occurrences(db, rem)
    if rem.status == "active":
        _generate_occurrences(db, rem)
    db.commit()
    db.refresh(rem)
    return _to_response(db, rem)


def set_family_reminder_status(
    db: Session,
    *,
    son_user_id: str,
    reminder_id: str,
    target_status: str,
) -> FamilyReminderResponse:
    rem = db.get(FamilyReminder, reminder_id)
    if rem is None or rem.created_by_son_id != son_user_id:
        raise AppError(
            code="reminder_not_found",
            message="Family reminder not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    _require_son_relationship(db, son_user_id, rem.relationship_id)

    rem.status = target_status
    rem.version += 1
    rem.updated_at = _utcnow()
    if target_status in ("paused", "cancelled"):
        _cancel_future_occurrences(db, rem)
    elif target_status == "active":
        _generate_occurrences(db, rem)
    db.commit()
    db.refresh(rem)
    return _to_response(db, rem)


def sync_device_reminders(
    db: Session, *, mother_user_id: str
) -> DeviceReminderSyncResponse:
    """Pull active upcoming occurrences & cancelled IDs for the mother's Android device."""
    now = _utcnow()
    active_rows = list(
        db.scalars(
            select(FamilyReminderOccurrence).where(
                FamilyReminderOccurrence.recipient_mother_id == mother_user_id,
                FamilyReminderOccurrence.status.in_(
                    ("scheduled", "synchronized_to_device", "due")
                ),
                FamilyReminderOccurrence.scheduled_at_utc >= now - timedelta(hours=1),
            )
            .order_by(FamilyReminderOccurrence.scheduled_at_utc.asc())
        ).all()
    )
    items: list[DeviceOccurrenceSyncItem] = []
    for occ in active_rows:
        rem = db.get(FamilyReminder, occ.reminder_id)
        if rem is None or rem.status != "active":
            continue
        if occ.status == "scheduled":
            occ.status = "synchronized_to_device"
            occ.synced_at = now
            occ.updated_at = now
        items.append(
            DeviceOccurrenceSyncItem(
                occurrence_id=occ.id,
                reminder_id=occ.reminder_id,
                reminder_version=occ.reminder_version,
                title=rem.title,
                category=rem.category,  # type: ignore[arg-type]
                spoken_message=occ.spoken_message_snapshot,
                scheduled_at_utc=occ.scheduled_at_utc,
                local_timezone=occ.local_timezone,
                status=occ.status,  # type: ignore[arg-type]
            )
        )

    cancelled_ids = list(
        db.scalars(
            select(FamilyReminderOccurrence.id).where(
                FamilyReminderOccurrence.recipient_mother_id == mother_user_id,
                FamilyReminderOccurrence.status == "cancelled",
                FamilyReminderOccurrence.updated_at >= now - timedelta(days=2),
            )
        ).all()
    )
    db.commit()
    return DeviceReminderSyncResponse(
        items=items,
        cancelled_occurrence_ids=cancelled_ids,
        server_time_utc=now,
    )


def update_device_occurrence_status(
    db: Session,
    *,
    mother_user_id: str,
    occurrence_id: str,
    payload: DeviceOccurrenceStatusUpdate,
) -> FamilyReminderOccurrenceResponse:
    """Mother's Android device reports honest lifecycle state (never guesses spoken/acked)."""
    occ = db.get(FamilyReminderOccurrence, occurrence_id)
    if occ is None or occ.recipient_mother_id != mother_user_id:
        raise AppError(
            code="occurrence_not_found",
            message="Reminder occurrence not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if payload.idempotency_key and occ.idempotency_key == payload.idempotency_key:
        return _to_occ_response(occ)

    now = _utcnow()
    occ.status = payload.status
    occ.idempotency_key = payload.idempotency_key
    occ.updated_at = now
    if payload.error_message is not None:
        occ.error_message = payload.error_message.strip() or None

    if payload.status == "synchronized_to_device" and occ.synced_at is None:
        occ.synced_at = now
    elif payload.status == "notification_displayed" and occ.notification_displayed_at is None:
        occ.notification_displayed_at = now
    elif payload.status == "speech_started" and occ.speech_started_at is None:
        occ.speech_started_at = now
    elif payload.status == "speech_completed" and occ.speech_completed_at is None:
        occ.speech_completed_at = now
    elif payload.status == "acknowledged" and occ.acknowledged_at is None:
        occ.acknowledged_at = now

    db.commit()
    db.refresh(occ)
    return _to_occ_response(occ)
