# Sakhie — Stage 12B End-to-End Travel Experience Integration

_Last updated: 2026-12-26 (branch `main`)._

## Implementation Checklist

- [x] `TravelActionCard` wired into `android/.../ui/screens/HomeScreen.kt` (right below `MusicPlayerCard`).
- [x] `TravelStrings.kt` updated with honest EN/HI/KN unavailable-price copy.
- [x] `TravelStringsTest.kt` added verifying localized honest copy.
- [x] Dashboard `api.ts` + `apiClient.ts` wired to existing `GET /api/v1/family/travel-actions`.
- [x] Dashboard `ActivityPage.tsx` displays Travel Requests with honest status (`options_available`, `Fare: Unavailable`, never claiming booked without confirmation).
- [x] Dashboard `ActivityTravel.test.tsx` added.
- [x] Existing Stage 8B & Stage 12 backend booking safety preserved (mother-only booking, quote expiry, >10% fare-change reconfirmation, idempotency, no blind retry).

## Provider Status

- Live ONDC/Beckn mobility fares & booking remain **BLOCKED** until BAP onboarding credentials (`MOBILITY_BECKN_BAP_URI`, `MOBILITY_BECKN_API_KEY`, `MOBILITY_BECKN_SUBSCRIBER_ID`) are configured in `.env`.
- Zero fabricated fares, drivers, ETAs, or bookings are ever returned.
