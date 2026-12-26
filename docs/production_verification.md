# Sakhie — Production Verification Matrix (Stage 15)

| Area | Check | Status | Evidence |
|---|---|---|---|
| **Backend Automated** | Full pytest suite | **PASS (AUTOMATED)** | **104 passed in 30.78s** (Stage 14) |
| **Dashboard Automated** | Vitest + TypeScript + Vite build | **PASS (AUTOMATED)** | **10 files / 18 passed**, `tsc --noEmit && vite build` passed |
| **Android Automated** | Unit tests + debug APK assembly | **PASS (AUTOMATED)** | `testDebugUnitTest assembleDebug` `BUILD SUCCESSFUL` |
| **Secret Scan** | Tracked repo scan for `.env`/keys/tokens | **PASS** | `SECRET_SCAN_CLEAN` (Stage 15) |
| **Local Live Stack** | Docker PostgreSQL + FastAPI + Sarvam EN/HI/KN | **PASS (LIVE)** | Stage 11 (`17/17`) & Stage 11B (`16/16`, concurrent replay `[201, 409]`) |
| **Groq Fallback** | Live broken-key HTTP 403 fallback | **PASS (LIVE)** | `qwen/qwen3.8-27b`, `fallback_used=True`, `latency_ms=385` |
| **AWS Backend / RDS / CloudFront** | Live AWS deployment | **BLOCKED** | AWS CLI not installed & no AWS credentials configured |
| **ONDC / Beckn Mobility** | Live auto/cab fares & booking | **BLOCKED** | Pending BAP onboarding & Ed25519 keys |
| **Push Notifications (FCM/APNs)** | Emergency push alerts | **BLOCKED** | Pending provider credentials (`pending_no_push_provider`) |
| **Physical Phone QR / Audio / Dialer** | On-device hardware walkthrough | **NOT TESTED** | No device attached to `adb devices` |
