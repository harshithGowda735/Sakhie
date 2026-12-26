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
- **Comparative 20-Task Benchmark (`bench/run_screen_tool_bench.py`, separated spoken vs. JSON tool prompts):**
  - **Sarvam (`sarvam-105b-conversations`):** **19/20 (95.0%)**, tool accuracy **13/14 (92.9%)**, `0` invalid JSON, `1` wrong tool (task `18`), `0` bad args, `0` safety violations, `0` HTTP errors, median latency **290 ms**.
  - **Groq (`qwen/qwen3.8-27b`):** **11/20 (55.0%)**, tool accuracy **6/14 (42.9%)**, `0` invalid JSON, `0` wrong tool, `0` bad args, `0` safety violations, **`8` HTTP 429 rate-limit errors**, median latency **306 ms**. (On the 12 calls that completed before rate limiting: 11/12 passed, 6/6 tool calls valid; only task `06` Kannada chat missed.)
  - **Routing Decision (Evidence-Based):** Keep `MAIN_BRAIN=sarvam`, `FALLBACK=groq` (`qwen/qwen3.8-27b`), `SCREEN_AGENT=sarvam`, `USE_OPENAI=no`. Sarvam outperformed Groq on completion reliability (0 vs. 8 HTTP 429s) and matched/beat median latency (290 ms vs. 306 ms) once given the dedicated JSON tool prompt (`backend/app/providers/tool_selection.py`).
  - **Live broken-Sarvam-key fallback test:** Verified standalone (`Sarvam HTTP 403 -> sarvam_auth_error -> groq qwen/qwen3.8-27b, latency_ms=385`). During the back-to-back benchmark burst, the trailing fallback probe hit Groq HTTP 429 (`groq_rate_limited`).

- **Production Hardening (Stage 14):** Security headers middleware added in `backend/app/main.py`; `EmergencyAssistCard` wired into `HomeScreen.kt`; Stage 14 readiness checklist written to `docs/stage14_production_readiness.md`.
- **Interactive Product Demo (`/demo`, Stage 13):** Isolated, resettable 6-step walkthrough (`DemoPage.tsx`) linking Mother's Android view & Son's Dashboard view with zero backend side effects. See `docs/stage13_demo.md` and `docs/stage13_product_completion_audit.md`.
- **Near-real-time dashboard updates (Stage 13):** Added 30s background refresh interval in `App.tsx` when signed in.

## What Is Broken / Stale

- `BUILD_PLAN.md` is stale: its header still states no source code exists.
- `UI_SPEC.md` is missing from the repository root (referenced in user prompts but not committed).
- `EmergencyAssistCard` is built and unit-tested, but not yet wired into the mother's main Android screen navigation.
- Prior to adding `chat_router.py`, chat completion calls had no automatic fallback to Groq on timeout/rate-limit/server/auth errors.

## What Is Missing / Untested

- **`GROQ_MODEL` not yet saved in `.env`:** `GROQ_API_KEY` is now present and live-verified; set `GROQ_MODEL=qwen/qwen3.8-27b` in `.env` so runtime fallback uses it automatically.
- **Real physical Android phone testing:** `adb devices` is empty; voice chat, spoken "yes" phone actions, and local alarm/TTS delivery have not yet been tested on real hardware.
- **External push provider (FCM/APNs):** Not configured; Stage 10A help requests honestly report `alert_delivery_status = "pending_no_push_provider"`.
- **Live travel booking provider (Stage 12 / 12B):** `TravelActionCard` is now wired into `HomeScreen.kt`, and `ActivityPage.tsx` displays real `GET /api/v1/family/travel-actions` records honestly. Live ONDC/Beckn mobility fares & booking remain **BLOCKED** pending BAP onboarding/keys (`MOBILITY_BECKN_BAP_URI`, `MOBILITY_BECKN_API_KEY`, `MOBILITY_BECKN_SUBSCRIBER_ID`). No fake fares or bookings are ever returned.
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
