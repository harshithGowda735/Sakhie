"""Stage 12 tests: mobility provider registry, Beckn adapter honesty, and safe booking simulation."""

from datetime import datetime, timedelta, timezone

from app.services.travel_providers import (
    BecknMobilityProvider,
    TravelBookingResult,
    TravelCancelResult,
    TravelProviderRegistry,
    TravelQuoteResult,
    UnconfiguredTravelProvider,
)


def test_beckn_provider_unconfigured_never_fabricates_fares_or_bookings():
    provider = BecknMobilityProvider()
    assert provider.is_configured is False

    quote = provider.discover_and_quote(
        pickup="Indiranagar",
        destination="ISKCON temple",
        vehicle_category="auto",
    )
    assert quote.provider == "beckn_ondc"
    assert quote.fare_source == "unavailable"
    assert quote.estimated_fare is None
    assert quote.quoted_fare is None
    assert quote.booking_supported is False

    booking = provider.book_ride(
        pickup="Indiranagar",
        destination="ISKCON temple",
        vehicle_category="auto",
        quoted_fare=None,
        idempotency_key="idemp-12-1",
    )
    assert booking.success is False
    assert booking.provider_booking_id is None
    assert booking.error_code == "provider_booking_unavailable"

    st = provider.get_booking_status(provider_booking_id="b-1")
    assert st.status == "unavailable"


def test_provider_registry_defaults_to_honest_unconfigured():
    registry = TravelProviderRegistry([UnconfiguredTravelProvider(), BecknMobilityProvider()])
    assert registry.list_names() == ["beckn_ondc", "unconfigured"]
    selected = registry.get()
    assert selected.name == "unconfigured"
    assert registry.get("beckn_ondc").name == "beckn_ondc"


def test_simulated_provider_contract_explicitly_labeled_unit_test():
    """Unit-test simulation ONLY (never represents live provider integration)."""

    class SimulatedMobilityProvider:
        name = "simulated_unit_test_only"

        def discover_and_quote(self, *, pickup, destination, vehicle_category):
            return TravelQuoteResult(
                provider=self.name,
                vehicle_category=vehicle_category,
                fare_source="provider_quote",
                estimated_fare=120.0,
                quoted_fare=120.0,
                currency="INR",
                estimated_duration_minutes=18,
                distance_km=5.4,
                quote_expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
                booking_supported=True,
            )

        def book_ride(self, *, pickup, destination, vehicle_category, quoted_fare, idempotency_key):
            return TravelBookingResult(
                success=True,
                provider=self.name,
                provider_booking_id=f"sim-{idempotency_key}",
            )

        def cancel_ride(self, *, provider_booking_id):
            return TravelCancelResult(success=True)

    sim = SimulatedMobilityProvider()
    q = sim.discover_and_quote(pickup="Home", destination="Temple", vehicle_category="auto")
    assert q.currency == "INR" and q.quoted_fare == 120.0 and q.booking_supported is True
    b = sim.book_ride(
        pickup="Home",
        destination="Temple",
        vehicle_category="auto",
        quoted_fare=q.quoted_fare,
        idempotency_key="k-1",
    )
    assert b.success is True and b.provider_booking_id == "sim-k-1"
    c = sim.cancel_ride(provider_booking_id=b.provider_booking_id or "")
    assert c.success is True
