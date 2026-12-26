# Sakhie — Stage 11 Real Android Device Validation Checklist

_Last updated: 2026-12-26 (branch `main`, commit `89ec319`)._

Classifications:
- **PASS** — verified on the physical device or against the real integration.
- **PASS (AUTOMATED)** — verified through automated tests only.
- **BLOCKED** — requires a missing provider, permission, device action, or external configuration.
- **NOT TESTED** — not yet verified.

## Phase 1 — Readiness Audit

- Branch / commit: `main` at `89ec319` (`PASS`)
- Android package ID: `com.sakhie.mother` (`versionName = "0.5.0"`, `minSdk = 24`, `targetSdk = 35`) (`PASS`)
- Debug APK: `android/app/build/outputs/apk/debug/app-debug.apk` (`24,861,735` bytes) (`PASS (AUTOMATED)`)
- Backend URL default in `build.gradle.kts`: `http://10.0.2.2:8000` (emulator loopback; physical device over USB should use `adb reverse tcp:8000 tcp:8000` or LAN IP override `-PSAKHIE_API_BASE_URL=...`) (`NOT TESTED` on phone)
- `adb devices -l`: **Empty — no physical Android device connected.** (`BLOCKED`)
- Live backend `/health`: `PASS` (`mock_mode: false`, `database: connected`)

## Phase 2 — Android Installation & Startup

- Install APK on physical device — `BLOCKED` (no device attached)
- Launch without crash — `BLOCKED`
- Login / QR pairing / consent state — `BLOCKED`
- Microphone permission & recording lifecycle — `BLOCKED`
- Offline / network interruption handling — `BLOCKED`

## Phase 3 — Real Voice Conversation (Sarvam STT/TTS)

- Kannada (`kn-IN`) — `BLOCKED` (no device attached; backend Sarvam STT/TTS live-verified in earlier stages)
- Hindi (`hi-IN`) — `BLOCKED` (TTS speaker `ritu` not yet live-verified)
- English (`en-IN`) — `BLOCKED` (TTS speaker `priya` not yet live-verified)
- Interruption / repeat / stop speaking / background noise — `BLOCKED`
- STT / LLM / TTS / total device latency measurements — `NOT TESTED`

## Phase 4 — Music End-to-End Testing

- Search, playback, pause/resume/next/stop, audio focus on physical phone — `BLOCKED` (no device attached)
- Backend music intent & action lifecycle — `PASS (AUTOMATED)`

## Phase 5 — Travel Fare Enquiry & Booking Safety

- Real mobility provider integration — `BLOCKED` (`UnconfiguredTravelProvider` active; no live ride provider credentials configured)
- Travel intent, confirmation gate, cancellation, and no-fake-booking safety — `PASS (AUTOMATED)`

## Phase 6 — Son-Managed Medicine / Family Reminders

- Backend reminder CRUD, creator-leak rejection, phone sync, status acks — `PASS (AUTOMATED)`
- Son web dashboard `RemindersPage` — `PASS (AUTOMATED)`
- Physical Android WorkManager notification & local TTS delivery — `BLOCKED` (no device attached)

## Phase 7 — Emergency Assistance

- Backend trusted contacts, help requests, negation guards, `dialer_opened -> contact_attempted` — `PASS (AUTOMATED)`
- `EmergencyStrings.kt` unit tests & `EmergencyAssistCard.kt` compilation — `PASS (AUTOMATED)`
- `EmergencyAssistCard` accessibility from main Android navigation — `BLOCKED` (built and unit-tested standalone; not yet wired into `HomeScreen.kt`)
- Physical Android `ACTION_DIAL` launch — `BLOCKED` (no device attached)
- Push alerts to son (FCM/APNs) — `BLOCKED` (honestly reported as `pending_no_push_provider`)

## Phase 8 — Son Dashboard Verification

- Vitest suite (8 files, 16 tests) & `tsc --noEmit && vite build` — `PASS (AUTOMATED)`
- Live end-to-end verification of real physical-phone turns on dashboard — `BLOCKED` (no device attached)

## Phase 9 — Automated Test Summary

- Backend pytest: **96 passed** (full regression suite green after `config.py` validator fix)
- Android Gradle: `testDebugUnitTest assembleDebug` — `BUILD SUCCESSFUL`
- Dashboard Vitest: **8 files, 16 passed** + `tsc --noEmit && vite build` passed

## Physical Device Connection Instructions

Connect your Android phone via USB with **Developer options → USB debugging** enabled, unlock the phone, accept the **Allow USB debugging** prompt, and verify with:

```powershell
& "C:\Users\harsh\AppData\Local\Android\Sdk\platform-tools\adb.exe" devices -l
```

If testing against the local Docker backend over USB, run:

```powershell
& "C:\Users\harsh\AppData\Local\Android\Sdk\platform-tools\adb.exe" reverse tcp:8000 tcp:8000
```
