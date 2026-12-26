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


@dataclass(frozen=True)
class TravelStatusResult:
    provider: str
    provider_booking_id: str
    status: str  # "confirmed" | "cancelled" | "pending" | "unknown" | "unavailable"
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


class BecknMobilityProvider:
    """ONDC / Beckn open-protocol mobility adapter (Namma Yatri-compatible).

    Requires official BAP onboarding (``bap_uri``, ``api_key``, ``subscriber_id``).
    When unconfigured, strictly returns unavailable results and NEVER invents
    fares, ETAs, driver details, or booking confirmations.
    """

    name = "beckn_ondc"

    def __init__(
        self,
        *,
        bap_uri: str = "",
        api_key: str = "",
        subscriber_id: str = "",
    ) -> None:
        self._bap_uri = bap_uri.strip().rstrip("/")
        self._api_key = api_key.strip()
        self._subscriber_id = subscriber_id.strip()

    @property
    def is_configured(self) -> bool:
        return bool(self._bap_uri and self._api_key and self._subscriber_id)

    def discover_and_quote(
        self,
        *,
        pickup: str | None,
        destination: str,
        vehicle_category: str,
    ) -> TravelQuoteResult:
        if not self.is_configured:
            return TravelQuoteResult(
                provider=self.name,
                vehicle_category=vehicle_category,
                fare_source="unavailable",
                estimated_fare=None,
                quoted_fare=None,
                currency="INR",
                estimated_duration_minutes=None,
                distance_km=None,
                quote_expires_at=None,
                booking_supported=False,
                limitation_note=(
                    "ONDC/Beckn BAP credentials are not configured "
                    "(MOBILITY_BECKN_BAP_URI, MOBILITY_BECKN_API_KEY, MOBILITY_BECKN_SUBSCRIBER_ID)."
                ),
            )
        # Live signed Beckn search/on_search transport requires registered Ed25519 keys.
        return TravelQuoteResult(
            provider=self.name,
            vehicle_category=vehicle_category,
            fare_source="unavailable",
            estimated_fare=None,
            quoted_fare=None,
            currency="INR",
            estimated_duration_minutes=None,
            distance_km=None,
            quote_expires_at=None,
            booking_supported=False,
            limitation_note="Live Beckn signed transport is pending BAP network onboarding verification.",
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
                "Live Beckn booking is unavailable until ONDC/Beckn BAP onboarding "
                "and signed transport are verified."
            ),
        )

    def get_booking_status(self, *, provider_booking_id: str) -> TravelStatusResult:
        return TravelStatusResult(
            provider=self.name,
            provider_booking_id=provider_booking_id,
            status="unavailable",
            error_code="provider_status_unavailable",
            error_message="Live booking status lookup requires an active Beckn BAP connection.",
        )

    def cancel_ride(self, *, provider_booking_id: str) -> TravelCancelResult:
        return TravelCancelResult(
            success=False,
            error_code="provider_cancel_unavailable",
            error_message="Live Beckn cancellation requires an active Beckn BAP connection.",
        )


class TravelProviderRegistry:
    """Selects an authorized mobility provider without leaking HTTP details to orchestrators."""

    def __init__(self, providers: list[TravelProvider] | None = None) -> None:
        self._providers: dict[str, TravelProvider] = {}
        for p in providers or [UnconfiguredTravelProvider()]:
            self._providers[p.name] = p

    def get(self, name: str | None = None) -> TravelProvider:
        if name and name in self._providers:
            return self._providers[name]
        for p in self._providers.values():
            if isinstance(p, BecknMobilityProvider) and p.is_configured:
                return p
        return self._providers.get("unconfigured") or UnconfiguredTravelProvider()

    def list_names(self) -> list[str]:
        return sorted(self._providers.keys())
