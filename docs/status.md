# Sakhie — Status Snapshot

_Last verified: 2026-12-26 (branch `main`, baseline commit `b3d3953`)._

This document records only what has actually been run and verified in this repository.

## Routing Settings (Active Override)

These override `BUILD_PLAN.md` wherever OpenAI was listed as a fallback:

- `MAIN_BRAIN = sarvam`
- `FALLBACK = groq` (text reasoning only; speech STT/TTS stays on Sarvam)
- `SCREEN_AGENT = sarvam` (switch to `groq` only if Sarvam fails the 20-task benchmark in `bench/`)
- `USE_OPENAI = no`

## What Works (Verified by Running)

- **Backend API & PostgreSQL (`docker compose`):**
  - `GET /health` returns `{"status":"ok","app_name":"Sakhie Backend","environment":"development","mock_mode":false,"database":"connected"}`.
  - Live PostgreSQL migrated to `0012_stage10a_safety (head)`.
  - Clean SQLite Alembic round-trip `0001 -> 0012 -> 0011 -> 0012` passed.
  - Full backend pytest suite: **81 passed** (Stages 1–10A, including safety intent false-positive guards, payment safety, QR pairing, consent, music actions, travel actions, medicine/family reminders, and orchestrator).
- **Son's Web Dashboard (`dashboard/`):**
  - Vitest: **8 test files, 16 tests passed** (`RemindersPage`, `SafetyPage`, `FamilyVisibility`, `FamilyConnection`, `PhonePreview`, `App`, `apiClient`, `wavRecorder`).
  - Production build: `tsc --noEmit && vite build` passed.
- **Mother's Android App (`android/`):**
  - Gradle `testDebugUnitTest assembleDebug`: `BUILD SUCCESSFUL` (`app-debug.apk` size `24,861,735` bytes).
  - Includes `EmergencyStrings.kt`, `EmergencyAssistCard.kt`, `TravelActionCard.kt`, `MusicPlayerCard.kt`, `FamilyReminderDeliveryWorker.kt`.
- **Sarvam AI Live Credentials:**
  - `SARVAM_API_KEY` is present in root `.env`.
  - Verified live defaults: STT `saaras:v4`, Chat `sarvam-105b-conversations`, TTS `bulbul:v3` (Kannada speaker `rupali` at `24000 Hz`).

- **Groq Provider & Fallback Routing (`backend/app/providers/`):**
  - Added `groq_chat.py` (OpenAI-compatible `https://api.groq.com/openai/v1`), `chat_router.py` (`MAIN_BRAIN` -> `FALLBACK` with non-repeat prefix stripping, single-execution action guard, and provider/model/latency logging), and `.env.example` entries.
  - Verified with `pytest tests/test_groq_and_routing.py tests/test_orchestrator.py tests/test_stage10a_safety.py` (**14 passed in 3.38s**), including simulated broken Sarvam key (`HTTP 401`) falling back to Groq.
- **20-Task Screen & Tool Benchmark (`bench/run_screen_tool_bench.py`):**
  - **Sarvam (`sarvam-105b-conversations`):** **7/20 (35.0%)**, median latency **257 ms** (0 HTTP errors; conversational/safety items `01, 02, 12, 15, 16, 17, 19` passed, while JSON tool-call items failed because the spoken-companion system prompt discourages technical JSON output).
  - **Groq:** skipped (`GROQ_API_KEY` or `GROQ_MODEL` not yet set in `.env`).

## What Is Broken / Stale

- `BUILD_PLAN.md` is stale: its header still states no source code exists.
- `UI_SPEC.md` is missing from the repository root (referenced in user prompts but not committed).
- `EmergencyAssistCard` is built and unit-tested, but not yet wired into the mother's main Android screen navigation.
- Prior to adding `chat_router.py`, chat completion calls had no automatic fallback to Groq on timeout/rate-limit/server/auth errors.

## What Is Missing / Untested

- **`GROQ_API_KEY` is not yet set in `.env`:** Live `GET https://api.groq.com/openai/v1/models` and live Groq 20-task benchmark cannot run until the key is added.
- **Real physical Android phone testing:** `adb devices` is empty; voice chat, spoken "yes" phone actions, and local alarm/TTS delivery have not yet been tested on real hardware.
- **External push provider (FCM/APNs):** Not configured; Stage 10A help requests honestly report `alert_delivery_status = "pending_no_push_provider"`.
- **Live travel booking provider:** `UnconfiguredTravelProvider` is active; no real ride provider credentials are configured.
- **Family voice consent cloning:** Intentionally kept out of scope so every family recording remains genuine (no synthetic voice cloning).
- **Unfinished story flow:** Not yet implemented end-to-end.
- **Hindi & English Sarvam TTS live verification:** Only Kannada (`rupali`) has been live-verified with `bulbul:v3`.

## Finish Order Tracking

1. Voice chat on a real phone — _Pending physical Android device._
2. Phone actions with a spoken "yes" — _Backend & Android actions built; real-phone test pending._
3. Reminders — _Backend, dashboard & Android worker built; real-phone test pending._
4. Family member's voice, with consent — _Genuine voice notes built; voice cloning intentionally not enabled._
5. Unfinished story — _Not started._
6. Web dashboard and landing page — _Built and passing Vitest/Vite build._
