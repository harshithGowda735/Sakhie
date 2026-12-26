"""Durable, timezone-aware medicine reminder scheduling and safe response service.

STRICT SAFETY: Never prescribes, infers dosage, doubles doses, or treats silence
as medication taken. Only explicit mother acknowledgement marks an occurrence taken.
"""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import (
    FamilyRelationship,
    MedicineReminder,
    MedicineReminderOccurrence,
    User,
)
from app.schemas.medicine import (
    MedicineOccurrenceRespondRequest,
    MedicineReminderCreateRequest,
    MedicineReminderOccurrenceResponse,
    MedicineReminderResponse,
    MedicineReminderUpdateRequest,
)
from app.services.pairing_service import has_consent_for_permission

SCHEDULING_HORIZON_DAYS = 7


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _validate_tz(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name.strip())
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise AppError(
            code="invalid_timezone",
            message=f"Unsupported IANA timezone: '{tz_name}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc


def _require_mother(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AppError(
            code="user_not_found",
            message="User not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if user.role != "elderly":
        raise AppError(
            code="forbidden_role",
            message="Only the mother can create, edit, confirm, or cancel her medicine reminders.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return user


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


def _generate_upcoming_occurrences(
    db: Session,
    reminder: MedicineReminder,
    *,
    horizon_days: int = SCHEDULING_HORIZON_DAYS,
) -> list[MedicineReminderOccurrence]:
    """Generate bounded, DST-safe UTC occurrences idempotently for an active reminder."""
    if reminder.status != "active":
        return []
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

    created: list[MedicineReminderOccurrence] = []
    days_to_check = 1 if reminder.schedule_type == "once" else horizon_days
    for offset in range(days_to_check):
        d = base_d + timedelta(days=offset)
        if end_d and d > end_d:
            break
        if allowed_days is not None and d.weekday() not in allowed_days:
            continue
        local_dt = datetime.combine(d, local_t, tzinfo=tz)
        utc_dt = local_dt.astimezone(timezone.utc)
        existing = db.scalar(
            select(MedicineReminderOccurrence).where(
                MedicineReminderOccurrence.reminder_id == reminder.id,
                MedicineReminderOccurrence.scheduled_at_utc == utc_dt,
            )
        )
        if existing is not None:
            continue
        occ = MedicineReminderOccurrence(
            reminder_id=reminder.id,
            user_id=reminder.user_id,
            scheduled_at_utc=utc_dt,
            local_timezone=reminder.timezone,
            status="scheduled",
            notification_id=f"med-{reminder.id[:8]}-{d.isoformat()}",
        )
        db.add(occ)
        created.append(occ)
    db.flush()
    return created


def _to_occ_response(o: MedicineReminderOccurrence) -> MedicineReminderOccurrenceResponse:
    return MedicineReminderOccurrenceResponse(
        id=o.id,
        reminder_id=o.reminder_id,
        scheduled_at_utc=o.scheduled_at_utc,
        local_timezone=o.local_timezone,
        status=o.status,  # type: ignore[arg-type]
        delivered_at=o.delivered_at,
        responded_at=o.responded_at,
        response_type=o.response_type,
        snoozed_until=o.snoozed_until,
        notification_id=o.notification_id,
    )


def _to_response(db: Session, r: MedicineReminder) -> MedicineReminderResponse:
    upcoming = list(
        db.scalars(
            select(MedicineReminderOccurrence)
            .where(MedicineReminderOccurrence.reminder_id == r.id)
            .order_by(MedicineReminderOccurrence.scheduled_at_utc.asc())
            .limit(7)
        ).all()
    )
    return MedicineReminderResponse(
        id=r.id,
        title=r.title,
        medicine_name=r.medicine_name,
        schedule_type=r.schedule_type,  # type: ignore[arg-type]
        scheduled_local_time=r.scheduled_local_time,
        timezone=r.timezone,
        recurrence_days=r.recurrence_days,
        start_date=r.start_date,
        end_date=r.end_date,
        user_provided_instructions=r.user_provided_instructions,
        status=r.status,  # type: ignore[arg-type]
        confirmed_at=r.confirmed_at,
        created_at=r.created_at,
        updated_at=r.updated_at,
        upcoming_occurrences=[_to_occ_response(o) for o in upcoming],
    )


def create_medicine_reminder(
    db: Session, *, user_id: str, payload: MedicineReminderCreateRequest
) -> MedicineReminderResponse:
    _require_mother(db, user_id)
    _validate_tz(payload.timezone)
    _parse_hhmm(payload.scheduled_local_time)

    rel = db.scalar(
        select(FamilyRelationship)
        .where(
            FamilyRelationship.elderly_user_id == user_id,
            FamilyRelationship.status == "accepted",
        )
        .order_by(FamilyRelationship.is_primary_contact.desc())
        .limit(1)
    )
    now = _utcnow()
    rec_days = (
        ",".join(str(d) for d in sorted(set(payload.recurrence_days)))
        if payload.recurrence_days
        else None
    )
    rem = MedicineReminder(
        user_id=user_id,
        family_relationship_id=rel.id if rel else None,
        title=payload.title.strip(),
        medicine_name=payload.medicine_name.strip() if payload.medicine_name else None,
        schedule_type=payload.schedule_type,
        scheduled_local_time=payload.scheduled_local_time,
        timezone=payload.timezone.strip(),
        recurrence_days=rec_days,
        start_date=payload.start_date,
        end_date=payload.end_date,
        user_provided_instructions=(
            payload.user_provided_instructions.strip()
            if payload.user_provided_instructions
            else None
        ),
        status="active" if payload.confirm_immediately else "pending_confirmation",
        created_by=user_id,
        confirmed_at=now if payload.confirm_immediately else None,
        created_at=now,
        updated_at=now,
    )
    db.add(rem)
    db.flush()
    if rem.status == "active":
        _generate_upcoming_occurrences(db, rem)
    db.commit()
    db.refresh(rem)
    return _to_response(db, rem)


def confirm_medicine_reminder(
    db: Session, *, reminder_id: str, user_id: str
) -> MedicineReminderResponse:
    _require_mother(db, user_id)
    rem = db.get(MedicineReminder, reminder_id)
    if rem is None or rem.user_id != user_id:
        raise AppError(
            code="reminder_not_found",
            message="Medicine reminder not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if rem.status == "cancelled":
        raise AppError(
            code="reminder_cancelled",
            message="Cannot confirm a cancelled reminder.",
            status_code=status.HTTP_409_CONFLICT,
        )
    rem.status = "active"
    rem.confirmed_at = _utcnow()
    rem.updated_at = _utcnow()
    _generate_upcoming_occurrences(db, rem)
    db.commit()
    db.refresh(rem)
    return _to_response(db, rem)


def update_medicine_reminder(
    db: Session,
    *,
    reminder_id: str,
    user_id: str,
    payload: MedicineReminderUpdateRequest,
) -> MedicineReminderResponse:
    _require_mother(db, user_id)
    rem = db.get(MedicineReminder, reminder_id)
    if rem is None or rem.user_id != user_id:
        raise AppError(
            code="reminder_not_found",
            message="Medicine reminder not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if payload.title is not None:
        rem.title = payload.title.strip()
    if payload.medicine_name is not None:
        rem.medicine_name = payload.medicine_name.strip() or None
    if payload.scheduled_local_time is not None:
        _parse_hhmm(payload.scheduled_local_time)
        rem.scheduled_local_time = payload.scheduled_local_time
    if payload.timezone is not None:
        _validate_tz(payload.timezone)
        rem.timezone = payload.timezone.strip()
    if payload.user_provided_instructions is not None:
        rem.user_provided_instructions = payload.user_provided_instructions.strip() or None
    rem.updated_at = _utcnow()
    db.commit()
    db.refresh(rem)
    return _to_response(db, rem)


def set_reminder_status(
    db: Session, *, reminder_id: str, user_id: str, target_status: str
) -> MedicineReminderResponse:
    _require_mother(db, user_id)
    rem = db.get(MedicineReminder, reminder_id)
    if rem is None or rem.user_id != user_id:
        raise AppError(
            code="reminder_not_found",
            message="Medicine reminder not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    rem.status = target_status
    rem.updated_at = _utcnow()
    if target_status == "active":
        _generate_upcoming_occurrences(db, rem)
    db.commit()
    db.refresh(rem)
    return _to_response(db, rem)


def respond_to_occurrence(
    db: Session,
    *,
    occurrence_id: str,
    user_id: str,
    payload: MedicineOccurrenceRespondRequest,
) -> MedicineReminderOccurrenceResponse:
    _require_mother(db, user_id)
    occ = db.get(MedicineReminderOccurrence, occurrence_id)
    if occ is None or occ.user_id != user_id:
        raise AppError(
            code="occurrence_not_found",
            message="Reminder occurrence not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if payload.idempotency_key and occ.idempotency_key == payload.idempotency_key:
        return _to_occ_response(occ)

    now = _utcnow()
    occ.responded_at = now
    occ.response_type = payload.response_type
    occ.idempotency_key = payload.idempotency_key
    occ.updated_at = now

    if payload.response_type == "taken":
        occ.status = "acknowledged_taken"
        occ.snoozed_until = None
    elif payload.response_type == "snooze":
        occ.status = "snoozed"
        occ.snoozed_until = now + timedelta(minutes=payload.snooze_minutes)
    else:
        occ.status = "skipped"
        occ.snoozed_until = None

    db.commit()
    db.refresh(occ)
    return _to_occ_response(occ)


def list_user_reminders(
    db: Session, *, user_id: str, limit: int = 20, offset: int = 0
) -> tuple[list[MedicineReminderResponse], int]:
    cond = [MedicineReminder.user_id == user_id]
    total = db.scalar(select(func.count(MedicineReminder.id)).where(*cond)) or 0
    rows = list(
        db.scalars(
            select(MedicineReminder)
            .where(*cond)
            .order_by(MedicineReminder.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_response(db, r) for r in rows], int(total)


def list_reminder_occurrences(
    db: Session, *, reminder_id: str, user_id: str
) -> list[MedicineReminderOccurrenceResponse]:
    rem = db.get(MedicineReminder, reminder_id)
    if rem is None or rem.user_id != user_id:
        raise AppError(
            code="reminder_not_found",
            message="Medicine reminder not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    rows = list(
        db.scalars(
            select(MedicineReminderOccurrence)
            .where(MedicineReminderOccurrence.reminder_id == reminder_id)
            .order_by(MedicineReminderOccurrence.scheduled_at_utc.asc())
        ).all()
    )
    return [_to_occ_response(o) for o in rows]


def list_family_medicine_reminders(
    db: Session, *, caregiver_user_id: str, limit: int = 30, offset: int = 0
) -> tuple[list[MedicineReminderResponse], int]:
    """Read-only son dashboard view (strictly gated by share_medicine_reminders consent!)."""
    rels = list(
        db.scalars(
            select(FamilyRelationship).where(
                FamilyRelationship.caregiver_user_id == caregiver_user_id,
                FamilyRelationship.status == "accepted",
            )
        ).all()
    )
    if not rels:
        return [], 0

    consented = [
        r for r in rels if has_consent_for_permission(db, r.id, "share_medicine_reminders")
    ]
    if not consented:
        raise AppError(
            code="consent_required",
            message="Your mother has not granted permission to share medicine reminders.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    rel_ids = [r.id for r in consented]
    cond = [MedicineReminder.family_relationship_id.in_(rel_ids)]
    total = db.scalar(select(func.count(MedicineReminder.id)).where(*cond)) or 0
    rows = list(
        db.scalars(
            select(MedicineReminder)
            .where(*cond)
            .order_by(MedicineReminder.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_response(db, r) for r in rows], int(total)
