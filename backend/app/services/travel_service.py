"""Safe travel action orchestration with strict state transitions and confirmation gates."""

from datetime import datetime, timezone

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.db.models import FamilyActivityEvent, FamilyRelationship, TravelAction, User
from app.schemas.travel import (
    TravelActionResponse,
    TravelConfirmRequest,
    TravelQuoteRequest,
    TravelSearchRequest,
)
from app.services.family_visibility_service import record_activity_event
from app.services.pairing_service import has_consent_for_permission
from app.services.travel_providers import TravelProvider, get_default_travel_provider

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "requested": {"awaiting_clarification", "discovering", "failed", "cancelled"},
    "awaiting_clarification": {"discovering", "cancelled", "expired"},
    "discovering": {"options_available", "awaiting_confirmation", "failed", "cancelled"},
    "options_available": {"awaiting_confirmation", "discovering", "expired", "cancelled"},
    "awaiting_confirmation": {"booking", "discovering", "expired", "cancelled"},
    "booking": {"confirmed", "failed", "cancellation_pending"},
    "confirmed": {"cancellation_pending", "cancelled"},
    "cancellation_pending": {"cancelled", "failed"},
    "cancelled": set(),
    "failed": {"discovering", "cancelled"},
    "expired": {"discovering", "cancelled"},
}

FARE_CHANGE_THRESHOLD_RATIO = 0.10  # >10% change requires re-confirmation


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _transition(row: TravelAction, next_status: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(row.status, set())
    if next_status not in allowed and next_status != row.status:
        raise AppError(
            code="invalid_travel_state_transition",
            message=f"Cannot move travel action from '{row.status}' to '{next_status}'.",
            status_code=status.HTTP_409_CONFLICT,
        )
    row.status = next_status
    row.updated_at = _utcnow()


def _to_response(row: TravelAction) -> TravelActionResponse:
    return TravelActionResponse(
        id=row.id,
        action_type=row.action_type,  # type: ignore[arg-type]
        status=row.status,  # type: ignore[arg-type]
        source_utterance=row.source_utterance,
        pickup_location=row.pickup_location,
        destination=row.destination,
        provider=row.provider,
        vehicle_category=row.vehicle_category,
        fare_source=row.fare_source,
        estimated_fare=row.estimated_fare,
        quoted_fare=row.quoted_fare,
        currency=row.currency,
        estimated_duration_minutes=row.estimated_duration_minutes,
        distance_km=row.distance_km,
        quote_expires_at=row.quote_expires_at,
        provider_booking_id=row.provider_booking_id,
        confirmation_timestamp=row.confirmation_timestamp,
        booking_timestamp=row.booking_timestamp,
        error_code=row.error_code,
        error_message=row.error_message,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _require_mother_role(db: Session, user_id: str) -> User:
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
            message="Only the mother can request, confirm, or cancel her rides.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return user


def _sync_activity(db: Session, row: TravelAction, status_val: str, summary: str) -> None:
    if not row.activity_event_id:
        return
    ev = db.get(FamilyActivityEvent, row.activity_event_id)
    if ev is not None:
        ev.status = status_val
        ev.summary_text = summary


def search_travel(
    db: Session,
    *,
    user_id: str,
    payload: TravelSearchRequest,
    provider: TravelProvider | None = None,
) -> TravelActionResponse:
    """Create a travel discovery action and fetch estimate/quote (NEVER books)."""
    _require_mother_role(db, user_id)
    cleaned_key = (payload.idempotency_key or "").strip() or None
    if cleaned_key:
        existing = db.scalar(
            select(TravelAction).where(
                TravelAction.user_id == user_id,
                TravelAction.idempotency_key == cleaned_key,
            )
        )
        if existing is not None:
            return _to_response(existing)

    active_provider = provider or get_default_travel_provider()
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
    quote = active_provider.discover_and_quote(
        pickup=payload.pickup_location,
        destination=payload.destination,
        vehicle_category=payload.vehicle_category,
    )

    action_status = (
        "awaiting_confirmation"
        if quote.booking_supported and (quote.quoted_fare is not None or quote.estimated_fare is not None)
        else "options_available"
    )
    summary = (
        f"Travel estimate requested to {payload.destination} "
        f"({quote.vehicle_category}, provider: {quote.provider})."
    )

    activity_event_id: str | None = None
    if rel is not None:
        events = record_activity_event(
            db=db,
            elderly_user_id=user_id,
            relationship_id=rel.id,
            action_type="travel_request",
            source="mother",
            status_value="awaiting_approval" if action_status == "awaiting_confirmation" else "requested",
            summary_text=summary,
            session_id=payload.session_id,
            user_utterance=f"Find {payload.vehicle_category} to {payload.destination}",
            understood_intent="FIND_AUTO" if payload.vehicle_category == "auto" else "FIND_RIDE",
            commit=False,
        )
        if events:
            activity_event_id = events[0].id

    row = TravelAction(
        user_id=user_id,
        session_id=payload.session_id,
        family_relationship_id=rel.id if rel else None,
        activity_event_id=activity_event_id,
        action_type="FIND_AUTO" if payload.vehicle_category == "auto" else "FIND_CAB",
        status=action_status,
        source_utterance=f"Find {payload.vehicle_category} to {payload.destination}",
        pickup_location=payload.pickup_location,
        destination=payload.destination,
        provider=quote.provider,
        vehicle_category=quote.vehicle_category,
        fare_source=quote.fare_source,
        estimated_fare=quote.estimated_fare,
        quoted_fare=quote.quoted_fare,
        currency=quote.currency,
        estimated_duration_minutes=quote.estimated_duration_minutes,
        distance_km=quote.distance_km,
        quote_expires_at=quote.quote_expires_at,
        idempotency_key=cleaned_key,
        error_code=None if quote.booking_supported else "provider_booking_unavailable",
        error_message=quote.limitation_note,
        created_at=now,
        updated_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_response(row)


def refresh_travel_quote(
    db: Session,
    *,
    action_id: str,
    user_id: str,
    payload: TravelQuoteRequest,
    provider: TravelProvider | None = None,
) -> TravelActionResponse:
    _require_mother_role(db, user_id)
    row = db.get(TravelAction, action_id)
    if row is None or row.user_id != user_id:
        raise AppError(
            code="travel_action_not_found",
            message="Travel action not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if payload.pickup_location:
        row.pickup_location = payload.pickup_location
    if payload.destination:
        row.destination = payload.destination
    if payload.vehicle_category:
        row.vehicle_category = payload.vehicle_category

    active_provider = provider or get_default_travel_provider()
    quote = active_provider.discover_and_quote(
        pickup=row.pickup_location,
        destination=row.destination or "",
        vehicle_category=row.vehicle_category or "auto",
    )
    row.provider = quote.provider
    row.fare_source = quote.fare_source
    row.estimated_fare = quote.estimated_fare
    row.quoted_fare = quote.quoted_fare
    row.estimated_duration_minutes = quote.estimated_duration_minutes
    row.distance_km = quote.distance_km
    row.quote_expires_at = quote.quote_expires_at
    row.error_code = None if quote.booking_supported else "provider_booking_unavailable"
    row.error_message = quote.limitation_note
    _transition(row, "awaiting_confirmation" if quote.booking_supported else "options_available")
    db.commit()
    db.refresh(row)
    return _to_response(row)


def confirm_and_book_ride(
    db: Session,
    *,
    action_id: str,
    user_id: str,
    payload: TravelConfirmRequest,
    provider: TravelProvider | None = None,
) -> TravelActionResponse:
    """Validate explicit mother confirmation, quote freshness, and unchanged details before booking."""
    _require_mother_role(db, user_id)
    stmt = select(TravelAction).where(TravelAction.id == action_id).with_for_update()
    row = db.scalar(stmt)
    if row is None or row.user_id != user_id:
        raise AppError(
            code="travel_action_not_found",
            message="Travel action not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    # Idempotency: already confirmed returns cleanly without booking twice!
    if row.status == "confirmed":
        return _to_response(row)

    if row.status != "awaiting_confirmation":
        raise AppError(
            code="confirmation_not_ready",
            message=f"This ride cannot be booked in status '{row.status}'.",
            status_code=status.HTTP_409_CONFLICT,
        )

    # Quote expiry check
    if row.quote_expires_at and _as_aware(row.quote_expires_at) <= _utcnow():
        _transition(row, "expired")
        row.error_code = "quote_expired"
        row.error_message = "The fare quote has expired. Please request a fresh quote."
        _sync_activity(db, row, "failed", "Travel quote expired before booking.")
        db.commit()
        raise AppError(
            code="quote_expired",
            message="The fare quote has expired. Please request a fresh quote.",
            status_code=status.HTTP_409_CONFLICT,
        )

    # Material destination / pickup change checks
    if payload.confirmed_destination and row.destination:
        if payload.confirmed_destination.strip().lower() != row.destination.strip().lower():
            raise AppError(
                code="destination_changed",
                message="Destination changed; please request a new quote and confirm again.",
                status_code=status.HTTP_409_CONFLICT,
            )
    if payload.confirmed_pickup and row.pickup_location:
        if payload.confirmed_pickup.strip().lower() != row.pickup_location.strip().lower():
            raise AppError(
                code="pickup_changed",
                message="Pickup location changed; please request a new quote and confirm again.",
                status_code=status.HTTP_409_CONFLICT,
            )

    # Material fare-change check (>10% difference requires re-confirmation)
    current_fare = row.quoted_fare if row.quoted_fare is not None else row.estimated_fare
    if payload.confirmed_fare is not None and current_fare is not None and current_fare > 0:
        ratio = abs(current_fare - payload.confirmed_fare) / current_fare
        if ratio > FARE_CHANGE_THRESHOLD_RATIO:
            raise AppError(
                code="fare_changed",
                message="Fare changed materially. Please review and confirm the updated fare.",
                status_code=status.HTTP_409_CONFLICT,
            )

    if not row.pickup_location or not row.destination:
        raise AppError(
            code="missing_locations",
            message="Pickup and destination are required before booking.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = _utcnow()
    row.confirmation_timestamp = now
    _transition(row, "booking")
    db.flush()

    active_provider = provider or get_default_travel_provider()
    booking_res = active_provider.book_ride(
        pickup=row.pickup_location,
        destination=row.destination,
        vehicle_category=row.vehicle_category or "auto",
        quoted_fare=current_fare,
        idempotency_key=row.idempotency_key or row.id,
    )

    if booking_res.success and booking_res.provider_booking_id:
        row.provider_booking_id = booking_res.provider_booking_id
        row.booking_timestamp = _utcnow()
        row.provider_response_metadata = booking_res.metadata_json
        row.error_code = None
        row.error_message = None
        _transition(row, "confirmed")
        _sync_activity(
            db,
            row,
            "completed",
            f"Ride confirmed to {row.destination} (ref: {row.provider_booking_id}).",
        )
    else:
        row.error_code = booking_res.error_code or "booking_failed"
        row.error_message = booking_res.error_message or "Could not complete booking."
        _transition(row, "failed")
        _sync_activity(db, row, "failed", f"Ride booking failed: {row.error_message}")

    db.commit()
    db.refresh(row)
    return _to_response(row)


def cancel_travel_action(
    db: Session,
    *,
    action_id: str,
    user_id: str,
    provider: TravelProvider | None = None,
) -> TravelActionResponse:
    _require_mother_role(db, user_id)
    row = db.get(TravelAction, action_id)
    if row is None or row.user_id != user_id:
        raise AppError(
            code="travel_action_not_found",
            message="Travel action not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if row.status == "cancelled":
        return _to_response(row)

    if row.status == "confirmed" and row.provider_booking_id:
        active_provider = provider or get_default_travel_provider()
        res = active_provider.cancel_ride(provider_booking_id=row.provider_booking_id)
        if not res.success:
            row.error_code = res.error_code or "cancel_failed"
            row.error_message = res.error_message or "Could not cancel booking."
            db.commit()
            raise AppError(
                code=row.error_code,
                message=row.error_message,
                status_code=status.HTTP_409_CONFLICT,
            )

    _transition(row, "cancelled")
    _sync_activity(db, row, "cancelled", f"Travel request to {row.destination or 'destination'} cancelled.")
    db.commit()
    db.refresh(row)
    return _to_response(row)


def list_user_travel_actions(
    db: Session, *, user_id: str, limit: int = 20, offset: int = 0
) -> tuple[list[TravelActionResponse], int]:
    cond = [TravelAction.user_id == user_id]
    total = db.scalar(select(func.count(TravelAction.id)).where(*cond)) or 0
    rows = list(
        db.scalars(
            select(TravelAction)
            .where(*cond)
            .order_by(TravelAction.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_response(r) for r in rows], int(total)


def get_user_travel_action(
    db: Session, *, action_id: str, user_id: str
) -> TravelActionResponse:
    row = db.get(TravelAction, action_id)
    if row is None or row.user_id != user_id:
        raise AppError(
            code="travel_action_not_found",
            message="Travel action not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return _to_response(row)


def list_family_travel_actions(
    db: Session, *, caregiver_user_id: str, limit: int = 30, offset: int = 0
) -> tuple[list[TravelActionResponse], int]:
    """Read-only son dashboard view (strictly consent-gated by share_activity_history)."""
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
        r for r in rels if has_consent_for_permission(db, r.id, "share_activity_history")
    ]
    if not consented:
        raise AppError(
            code="consent_required",
            message="Your mother has not granted permission to share activity history.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    rel_ids = [r.id for r in consented]
    cond = [TravelAction.family_relationship_id.in_(rel_ids)]
    total = db.scalar(select(func.count(TravelAction.id)).where(*cond)) or 0
    rows = list(
        db.scalars(
            select(TravelAction)
            .where(*cond)
            .order_by(TravelAction.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return [_to_response(r) for r in rows], int(total)
