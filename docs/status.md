# Sakhie — Status Snapshot (Final Stage 15)

_Last verified: 2026-12-26 (branch `main`). Stage 15 is the final planned implementation stage._

## Routing Settings (Active)

- `MAIN_BRAIN = sarvam` (`sarvam-105b-conversations`)
- `FALLBACK = groq` (`qwen/qwen3.8-27b`, text reasoning only; speech STT/TTS stays on Sarvam)
- `SCREEN_AGENT = sarvam` (19/20, 13/14 tool accuracy, 0 invalid JSON, 0 HTTP errors, 290 ms median)
- `USE_OPENAI = no`

## Verified Results

- **Backend pytest:** **104 passed** (Stage 14)
- **Dashboard Vitest + Build:** **10 files / 18 passed**, `tsc --noEmit && vite build` passed (Stage 13)
- **Android Gradle:** `testDebugUnitTest assembleDebug` **`BUILD SUCCESSFUL`** (Stage 14, includes `EmergencyAssistCard` & `TravelActionCard` wired into `HomeScreen.kt`)
- **Live E2E (Docker PostgreSQL + Sarvam EN/HI/KN):** Stage 11 **17/17 passed**; Stage 11B **16/16 passed** (concurrent replay race `[201, 409]`)
- **Groq Fallback:** Live broken-key HTTP 403 fallback verified (`qwen/qwen3.8-27b`, `latency_ms=385`)
- **Secret Scan:** Clean (zero `.env`, `.pem`, `.key`, keystores, or API keys tracked)
- **Documentation & CI:** World-class `README.md`, `docs/aws_architecture.md`, `docs/aws_deployment.md`, `docs/environment-variables.md`, `docs/production_verification.md`, `docs/release_checklist.md`, `.github/workflows/ci.yml`

## Remaining External Blockers

- **AWS live deployment:** **BLOCKED** — AWS CLI is not installed and no AWS credentials are configured on this workstation.
- **ONDC/Beckn mobility:** **BLOCKED** — awaiting BAP onboarding & signing keys (`BecknMobilityProvider` adapter ready).
- **Push notifications (FCM/APNs):** **BLOCKED** — honestly reports `pending_no_push_provider`.
- **Signed release APK/AAB:** **BLOCKED** — awaiting signing keystore configuration.
- **Physical device ADB walkthrough:** **NOT TESTED** via ADB (no device attached).
