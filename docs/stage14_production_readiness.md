# Sakhie — Stage 14 Production Readiness Checklist

_Last updated: 2026-12-26 (branch `main`). Stage 15 is the final AWS deployment & release stage._

## Security Hardening

- HTTP security headers middleware added to `backend/app/main.py` (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy: microphone=(), geolocation=()`).
- `app_env=production` strictly disables `X-User-Id` dev header even if `ALLOW_DEV_USER_HEADER=true`.
- `app_env=production` enforces strong `AUTH_JWT_SECRET` (>= 32 chars).
- Single-use SHA-256 hashed pairing invitations, concurrent replay race verified `[201, 409]`.
- Cross-family isolation verified across conversations, activity, travel, music, reminders, and safety events.
- `/demo` verified 100% isolated (zero network requests, zero real family data).

## External Integration Matrix

| Service | Status | Notes |
|---|---|---|
| **Sarvam AI** (`saaras:v4`, `sarvam-105b-conversations`, `bulbul:v3`) | **PASS (LIVE)** | Full EN/HI/KN audio round-trips verified; Kannnada speaker `rupali` verified at 24 kHz |
| **Groq** (`qwen/qwen3.8-27b`) | **PASS (LIVE)** | Fallback verified on Sarvam HTTP 403 (`latency_ms=385`); free-tier burst hits HTTP 429 |
| **PostgreSQL 16** | **PASS (LIVE)** | Migrated to `0012_stage10a_safety (head)` |
| **Music (Android local Media3/ExoPlayer)** | **PASS (AUTOMATED)** | Local device playback needs physical phone check |
| **ONDC / Beckn Mobility** | **BLOCKED (Pending Approval)** | Adapter ready (`BecknMobilityProvider`); awaits BAP keys |
| **Push Notifications (FCM/APNs)** | **BLOCKED (Pending Credentials)** | Honestly reports `pending_no_push_provider` |
| **AWS Hosting (Stage 15)** | **NOT TESTED** | Reserved for Stage 15 final deployment |

## Android & Dashboard

- `EmergencyAssistCard.kt` is now wired into `HomeScreen.kt` (alongside `MusicPlayerCard` and `TravelActionCard`).
- `DemoPage.tsx` (`/demo`) is completely independent of authentication and triggers zero API calls.
- Dashboard polls gently every 30s when authenticated (paused on landing & `/demo`).

## Stage 15 Deployment Prerequisites

1. Set strong `AUTH_JWT_SECRET` (>= 32 chars), `APP_ENV=production`, `SAKHIE_MOCK_MODE=false`, `ALLOW_DEV_USER_HEADER=false`.
2. Provision RDS PostgreSQL 16 and run `alembic upgrade head`.
3. Configure `SARVAM_API_KEY`, `GROQ_API_KEY`, `GROQ_MODEL=qwen/qwen3.8-27b`, and production `CORS_ORIGINS`.
4. Build and serve `dashboard/dist` over HTTPS; point `VITE_API_BASE_URL` to the production API URL.
5. Rebuild release/debug Android APK with the HTTPS production API base URL.
