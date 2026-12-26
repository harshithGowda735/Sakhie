# Sakhie — Stage 12 Mobility Provider Integration & Safe Booking

_Last updated: 2026-12-26 (branch `main`, baseline commit `095edde`)._

## 1. Existing Travel Implementation Audit (Stage 8B)

The repository already contains a complete, safe travel foundation (do **not** duplicate):
- **Intent parser:** `backend/app/services/travel_intent.py` (EN/HI/KN + romanized patterns, ambiguous destination detection).
- **Provider abstraction:** `backend/app/services/travel_providers.py` (`TravelProvider` protocol + honest `UnconfiguredTravelProvider`).
- **State machine & service:** `backend/app/services/travel_service.py` (strict `ALLOWED_TRANSITIONS`, mother-only booking/cancellation, quote expiry, >10% fare-change re-confirmation, idempotency keys, activity event sync, consent checks).
- **API routes:** `backend/app/api/routes/travel.py` (`POST /api/v1/travel/search`, `GET /api/v1/travel/actions`, `quote`, `confirm`, `cancel`).
- **Android UI:** `android/app/src/main/java/com/sakhie/mother/ui/components/TravelActionCard.kt` (unit-tested standalone; not yet wired into `HomeScreen.kt`).

**Request trace:**
Mother speaks → Sarvam STT → `conversation_orchestrator.py` / `travel_intent.py` → `travel_service.py` → `TravelProvider` (`UnconfiguredTravelProvider` when no partner credentials exist) → `TravelAction` persisted in PostgreSQL → spoken reply (no fake fares or bookings).

## 2. Official Mobility Provider Research (India)

| Provider | Official API Availability | Fares & Availability | Booking & Cancel | Access Requirement | Status |
|---|---|---|---|---|---|
| **Namma Yatri / ONDC (Beckn Protocol)** | Open Beckn mobility API (`search`, `select`, `init`, `confirm`, `status`, `cancel`) | Yes (when BAP onboarded) | Yes (when BAP onboarded) | ONDC/Beckn BAP registration + Ed25519 signing keys | **Best open-protocol candidate (`BLOCKED` — awaiting BAP onboarding/keys)** |
| **Uber (Rides / Guest Rides API)** | Official partner API | Yes | Yes (approved partners) | OAuth2 + commercial partner approval | **BLOCKED — commercial approval required** |
| **Ola** | No public self-serve consumer booking API | Partner-only | Partner-only | Commercial B2B agreement | **BLOCKED — no public self-serve API** |
| **Rapido** | No public self-serve developer booking API | No | No | Private partnership only | **UNAVAILABLE** |
| **Google Maps Routes / Places** | Public API (key required) | Route distance/duration only (not ride fares) | No | API key & billing | **Supplemental only (not a booking provider)** |

> **Honesty guarantee:** No consumer apps are scraped and no private APIs are reverse-engineered. No fares, ETAs, driver details, or booking confirmations are fabricated.

## 3. Provider Adapter Architecture

Extended `backend/app/services/travel_providers.py` cleanly without replacing Stage 8B:
- Preserved `TravelProvider`, `TravelQuoteResult`, `TravelBookingResult`, `TravelCancelResult`, and `UnconfiguredTravelProvider`.
- Added `TravelStatusResult` and `get_booking_status()` support via `TravelProviderWithStatus`.
- Added `BecknMobilityProvider` (honest config gate — returns `provider_not_configured` when `MOBILITY_BECKN_BAP_URI` / `MOBILITY_BECKN_API_KEY` are absent; never invents quotes or bookings).
- Added `TravelProviderRegistry` for clean provider selection without putting HTTP logic in the orchestrator.

## 4. Credentials / Onboarding Required for Live Fares & Booking

To enable live fares and booking via ONDC/Beckn mobility:
1. Register a **BAP (Buyer App Provider)** on ONDC / Namma Yatri open mobility network.
2. Provide in local `.env` (never commit):
   - `MOBILITY_BECKN_BAP_URI`
   - `MOBILITY_BECKN_API_KEY`
   - `MOBILITY_BECKN_SUBSCRIBER_ID`

## 5. Booking Confirmation & Safety Invariants

- All state transitions validated server-side (`ALLOWED_TRANSITIONS`).
- Mother-only role check (`403` for caregiver/other).
- Expired quotes or >10% fare increases require fresh confirmation.
- Idempotency keys prevent duplicate bookings.
- `book_ride` is **never** retried blindly when the outcome is uncertain (`uncertain_booking_status`).
- Live booking tests are **never** run automatically without explicit user approval.

## 6. Classification Summary

- Stage 8B state machine & safety invariants: **PASS (AUTOMATED)**
- `TravelProviderRegistry` & `BecknMobilityProvider` contract: **PASS (AUTOMATED)**
- Live external fare discovery & booking: **BLOCKED** (no ONDC/Beckn BAP or Uber partner credentials configured)
- Android `TravelActionCard` wiring into `HomeScreen.kt`: **NOT TESTED** on physical phone
