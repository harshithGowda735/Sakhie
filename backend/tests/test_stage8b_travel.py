"""Stage 8B tests: travel intents, safe booking workflow, provider honesty, and consent."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import AppError
from app.core.security import rate_limiter
from app.db.models import TravelAction
from app.db.session import get_db
from app.schemas.travel import TravelConfirmRequest, TravelSearchRequest
from app.services.travel_intent import detect_travel_intent
from app.services.travel_providers import (
    TravelBookingResult,
    TravelCancelResult,
    TravelQuoteResult,
)
from app.services.travel_service import (
    cancel_travel_action,
    confirm_and_book_ride,
    search_travel,
)


def _get_test_db(client: TestClient):
    gen = client.app.dependency_overrides[get_db]()
    return next(gen)


def _register(client: TestClient, *, name: str, email: str, password: str, role: str):
    return client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "role": role,
            "preferred_language": "kn-IN" if role == "elderly" else "en-IN",
        },
    ).json()


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


class _FakeAuthorizedProvider:
    name = "test-mobility"

    def __init__(self, quoted_fare: float = 120.0, succeed_booking: bool = True):
        self.quoted_fare = quoted_fare
        self.succeed_booking = succeed_booking
        self.book_calls = 0

    def discover_and_quote(self, *, pickup, destination, vehicle_category):
        return TravelQuoteResult(
            provider=self.name,
            vehicle_category=vehicle_category,
            fare_source="provider_quote",
            estimated_fare=self.quoted_fare,
            quoted_fare=self.quoted_fare,
            currency="INR",
            estimated_duration_minutes=25,
            distance_km=6.2,
            quote_expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            booking_supported=True,
        )

    def book_ride(self, *, pickup, destination, vehicle_category, quoted_fare, idempotency_key):
        self.book_calls += 1
        if not self.succeed_booking:
            return TravelBookingResult(
                success=False,
                provider=self.name,
                error_code="driver_unavailable",
                error_message="No auto drivers available right now.",
            )
        return TravelBookingResult(
            success=True,
            provider=self.name,
            provider_booking_id=f"BK-{idempotency_key[:8]}",
        )

    def cancel_ride(self, *, provider_booking_id):
        return TravelCancelResult(success=True)


def test_travel_intent_detection_multilingual():
    kn_auto = detect_travel_intent("Sakhie, nanage temple ge hogbeku. Auto huduku.")
    assert kn_auto is not None and kn_auto.intent == "FIND_AUTO"
    assert kn_auto.is_ambiguous_destination is True

    kn_fare = detect_travel_intent("Eshtu duddu agutte?")
    assert kn_fare is not None and kn_fare.intent == "GET_FARE_ESTIMATE"

    kn_book = detect_travel_intent("Auto book maadu.")
    assert kn_book is not None and kn_book.intent == "BOOK_RIDE"

    kn_cancel = detect_travel_intent("Booking cancel maadu.")
    assert kn_cancel is not None and kn_cancel.intent == "CANCEL_RIDE"

    hi_auto = detect_travel_intent("Sakhie, mujhe mandir jaana hai. Auto dhoondo.")
    assert hi_auto is not None and hi_auto.intent == "FIND_AUTO"
    assert detect_travel_intent("Kitna paisa lagega?").intent == "GET_FARE_ESTIMATE"  # type: ignore[union-attr]
    assert detect_travel_intent("Meri booking cancel karo.").intent == "CANCEL_RIDE"  # type: ignore[union-attr]

    en_auto = detect_travel_intent("Find an auto to ISKCON temple.")
    assert en_auto is not None and en_auto.intent == "FIND_AUTO"
    assert en_auto.destination is not None and "iskcon" in en_auto.destination.lower()
    assert en_auto.is_ambiguous_destination is False

    assert detect_travel_intent("How much will it cost?").intent == "GET_FARE_ESTIMATE"  # type: ignore[union-attr]
    assert detect_travel_intent("Cancel my ride.").intent == "CANCEL_RIDE"  # type: ignore[union-attr]
    assert detect_travel_intent("Play devotional music.") is None


def test_default_provider_never_fakes_booking_and_enforces_roles_consent(client: TestClient):
    rate_limiter.reset()
    son = _register(
        client,
        name="Arvind",
        email="arvind.travel@example.com",
        password="StrongPassword!123",
        role="caregiver",
    )
    mother = _register(
        client,
        name="Lakshmi",
        email="lakshmi.travel@example.com",
        password="StrongPassword!123",
        role="elderly",
    )
    son_hdr = _bearer(son["access_token"])
    mother_hdr = _bearer(mother["access_token"])

    # Son CANNOT search or book rides on mother's behalf.
    assert (
        client.post(
            "/api/v1/travel/search",
            headers=son_hdr,
            json={"destination": "ISKCON Temple", "vehicle_category": "auto"},
        ).status_code
        == 403
    )

    # Pair with activity history DISABLED.
    inv = client.post("/api/v1/pairing/invitations", headers=son_hdr, json={}).json()
    acc = client.post(
        "/api/v1/pairing/invitations/respond",
        headers=mother_hdr,
        json={
            "token_or_payload": inv["qr_payload"],
            "decision": "accept",
            "permissions": {"share_activity_history": False},
        },
    ).json()
    rel_id = acc["relationship_id"]

    # Default unconfigured provider NEVER claims booking_supported or confirmed!
    search = client.post(
        "/api/v1/travel/search",
        headers=mother_hdr,
        json={
            "pickup_location": "Malleshwaram",
            "destination": "ISKCON Temple",
            "vehicle_category": "auto",
            "idempotency_key": "travel-1",
        },
    )
    assert search.status_code == 200
    body = search.json()
    assert body["status"] == "options_available"
    assert body["fare_source"] == "unavailable"
    assert body["provider_booking_id"] is None
    assert body["error_code"] == "provider_booking_unavailable"

    # Trying to confirm an unconfigured option returns 409 (never fakes confirmed).
    assert (
        client.post(
            f"/api/v1/travel/actions/{body['id']}/confirm",
            headers=mother_hdr,
            json={},
        ).status_code
        == 409
    )

    # Consent disabled -> son gets 403.
    assert client.get("/api/v1/family/travel-actions", headers=son_hdr).status_code == 403

    # Mother enables activity sharing -> son can view read-only.
    client.patch(
        f"/api/v1/pairing/relationships/{rel_id}/consent",
        headers=mother_hdr,
        json={"share_activity_history": True},
    )
    fam = client.get("/api/v1/family/travel-actions", headers=son_hdr)
    assert fam.status_code == 200
    assert fam.json()["total"] == 1


def test_safe_booking_state_machine_fare_change_expiry_and_idempotency(client: TestClient):
    rate_limiter.reset()
    mother = _register(
        client,
        name="Lakshmi",
        email="lakshmi.sm@example.com",
        password="StrongPassword!123",
        role="elderly",
    )
    db = _get_test_db(client)
    provider = _FakeAuthorizedProvider(quoted_fare=120.0, succeed_booking=True)

    try:
        res = search_travel(
            db,
            user_id=mother["user"]["id"],
            payload=TravelSearchRequest(
                pickup_location="Home",
                destination="ISKCON Temple",
                vehicle_category="auto",
                idempotency_key="sm-1",
            ),
            provider=provider,
        )
        assert res.status == "awaiting_confirmation"
        assert res.quoted_fare == 120.0

        # Material fare change (>10%) requires re-confirmation!
        with pytest.raises(AppError) as exc:
            confirm_and_book_ride(
                db,
                action_id=res.id,
                user_id=mother["user"]["id"],
                payload=TravelConfirmRequest(
                    confirmed_fare=90.0,
                    confirmed_destination="ISKCON Temple",
                    confirmed_pickup="Home",
                ),
                provider=provider,
            )
        assert exc.value.code == "fare_changed"
        assert provider.book_calls == 0

        # Destination change rejected!
        with pytest.raises(AppError) as exc:
            confirm_and_book_ride(
                db,
                action_id=res.id,
                user_id=mother["user"]["id"],
                payload=TravelConfirmRequest(
                    confirmed_fare=120.0,
                    confirmed_destination="Different Temple",
                ),
                provider=provider,
            )
        assert exc.value.code == "destination_changed"

        # Valid explicit confirmation books ONCE.
        confirmed = confirm_and_book_ride(
            db,
            action_id=res.id,
            user_id=mother["user"]["id"],
            payload=TravelConfirmRequest(
                confirmed_fare=120.0,
                confirmed_destination="ISKCON Temple",
                confirmed_pickup="Home",
            ),
            provider=provider,
        )
        assert confirmed.status == "confirmed"
        assert confirmed.provider_booking_id is not None
        assert provider.book_calls == 1

        # Duplicate confirm call is idempotent (NEVER books a second ride!).
        confirmed_again = confirm_and_book_ride(
            db,
            action_id=res.id,
            user_id=mother["user"]["id"],
            payload=TravelConfirmRequest(confirmed_fare=120.0),
            provider=provider,
        )
        assert confirmed_again.status == "confirmed"
        assert provider.book_calls == 1

        # Cancellation works cleanly.
        cancelled = cancel_travel_action(
            db,
            action_id=res.id,
            user_id=mother["user"]["id"],
            provider=provider,
        )
        assert cancelled.status == "cancelled"

        # Expired quote rejected cleanly.
        res2 = search_travel(
            db,
            user_id=mother["user"]["id"],
            payload=TravelSearchRequest(
                pickup_location="Home",
                destination="Bull Temple",
                vehicle_category="auto",
                idempotency_key="sm-2",
            ),
            provider=provider,
        )
        row2 = db.get(TravelAction, res2.id)
        assert row2 is not None
        row2.quote_expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.commit()

        with pytest.raises(AppError) as exc:
            confirm_and_book_ride(
                db,
                action_id=res2.id,
                user_id=mother["user"]["id"],
                payload=TravelConfirmRequest(confirmed_fare=120.0),
                provider=provider,
            )
        assert exc.value.code == "quote_expired"
    finally:
        db.close()
