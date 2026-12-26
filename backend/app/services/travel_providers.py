"""Provider abstraction for geocoding, route/fare discovery, and safe ride booking.

IMPORTANT HONESTY GUARANTEE:
Consumer ride-hailing apps do NOT offer public self-serve booking APIs without
partner onboarding and credentials. When no authorized booking provider is
configured, ``UnconfiguredTravelProvider`` strictly reports
``booking_supported=False`` and NEVER fakes a confirmed ride or driver details.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol


@dataclass(frozen=True)
class TravelQuoteResult:
    provider: str
    vehicle_category: str
    fare_source: str  # "provider_quote" | "route_estimate" | "unavailable"
    estimated_fare: float | None
    quoted_fare: float | None
    currency: str
    estimated_duration_minutes: int | None
    distance_km: float | None
    quote_expires_at: datetime | None
    booking_supported: bool
    limitation_note: str | None = None


@dataclass(frozen=True)
class TravelBookingResult:
    success: bool
    provider: str
    provider_booking_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    metadata_json: str | None = None


@dataclass(frozen=True)
class TravelCancelResult:
    success: bool
    error_code: str | None = None
    error_message: str | None = None


class TravelProvider(Protocol):
    name: str

    def discover_and_quote(
        self,
        *,
        pickup: str | None,
        destination: str,
        vehicle_category: str,
    ) -> TravelQuoteResult: ...

    def book_ride(
        self,
        *,
        pickup: str,
        destination: str,
        vehicle_category: str,
        quoted_fare: float | None,
        idempotency_key: str,
    ) -> TravelBookingResult: ...

    def cancel_ride(self, *, provider_booking_id: str) -> TravelCancelResult: ...


class UnconfiguredTravelProvider:
    """Default honest provider when no authorized mobility partner API is configured.

    Never invents available autos/cabs, never quotes fake live fares, and never
    reports a booking as confirmed.
    """

    name = "unconfigured"

    def discover_and_quote(
        self,
        *,
        pickup: str | None,
        destination: str,
        vehicle_category: str,
    ) -> TravelQuoteResult:
        return TravelQuoteResult(
            provider=self.name,
            vehicle_category=vehicle_category,
            fare_source="unavailable",
            estimated_fare=None,
            quoted_fare=None,
            currency="INR",
            estimated_duration_minutes=None,
            distance_km=None,
            quote_expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            booking_supported=False,
            limitation_note=(
                "No authorized mobility booking provider is configured yet. "
                "Configure partner credentials (e.g., Google Maps Routes / mobility API) "
                "to enable live quotes and direct booking."
            ),
        )

    def book_ride(
        self,
        *,
        pickup: str,
        destination: str,
        vehicle_category: str,
        quoted_fare: float | None,
        idempotency_key: str,
    ) -> TravelBookingResult:
        return TravelBookingResult(
            success=False,
            provider=self.name,
            error_code="provider_booking_unavailable",
            error_message=(
                "Direct ride booking is not available right now because no authorized "
                "mobility provider is connected."
            ),
        )

    def cancel_ride(self, *, provider_booking_id: str) -> TravelCancelResult:
        return TravelCancelResult(
            success=False,
            error_code="provider_cancel_unavailable",
            error_message="Direct cancellation is unavailable without a connected booking provider.",
        )


def get_default_travel_provider() -> TravelProvider:
    """Return the active travel provider (honest unconfigured default)."""
    return UnconfiguredTravelProvider()
