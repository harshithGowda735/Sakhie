# Sakhie

**Technology that keeps families connected.**

> *"Beta, yeh phone mujhse nahi chalta."*

Sakhie is a multilingual, voice-first AI companion that helps elderly parents use everyday Android smartphones independently in **Kannada**, **Hindi**, and **English** — while keeping their families connected, informed, and reassured through explicit, mother-controlled consent.

![Stage 15 Release-Ready](https://img.shields.io/badge/stage-15%20final-2F6B22)
![Backend Tests](https://img.shields.io/badge/backend%20pytest-104%20passed-2F6B22)
![Dashboard Tests](https://img.shields.io/badge/dashboard%20vitest-18%20passed-2F6B22)
![Languages](https://img.shields.io/badge/languages-KN%20%7C%20HI%20%7C%20EN-55605A)

---

## The Problem

An elderly parent may own a smartphone yet still face daily friction navigating cluttered menus, finding devotional music, remembering scheduled medicines, arranging local travel, or calling family quickly. Meanwhile, children living in another city or country want to help — without turning every check-in into tech support or compromising their parent's dignity and privacy.

## The Solution

Sakhie replaces complex touch navigation with natural spoken conversations:

- *"Play my favourite devotional bhajan."*
- *"I need to go to the temple. Can you check an auto?"*
- *"Remind me about my evening tablet."*
- *"I need help. Call my son."*

The mother speaks into her **Android app** (no email or password required to onboard — she scans a QR code or enters a short connection code). Her son manages genuine voice notes, gentle reminders, trusted contacts, and consent-gated activity from the **React web dashboard**.

---

## Key Features

| Feature | Status | Notes |
|---|---|---|
| **Voice-first AI (`en-IN`, `kn-IN`, `hi-IN`)** | **Live & Verified** | Sarvam `saaras:v4` STT → `sarvam-105b-conversations` → `bulbul:v3` TTS (`rupali` live-verified for Kannada at 24 kHz) |
| **Provider Fallback Routing** | **Live & Verified** | `MAIN_BRAIN=sarvam`, `FALLBACK=groq` (`qwen/qwen3.8-27b`, text reasoning only), `SCREEN_AGENT=sarvam`, `USE_OPENAI=no` |
| **Passwordless Mother Onboarding** | **Live & Verified** | Single-use expiring QR code & manual connection code (`POST /api/v1/pairing/onboard`); concurrent replay race verified `[201, 409]` |
| **Consent-Gated Family Dashboard** | **Implemented & Tested** | `Today`, `Connection`, `Record`, `Voice Notes`, `Reminders`, `Chats`, `Activity`, `Safety`, `Payments`, `Settings`, `/demo` |
| **Genuine Son-to-Mother Voice Notes** | **Implemented & Tested** | Real audio recordings stored & played as-is — never voice-cloned or fabricated |
| **Son-Managed Reminders** | **Live & Verified** | Natural spoken delivery (blocks creator-leaking phrasing like *"your son created"*) |
| **Music Search & Controls** | **Implemented & Tested** | Media3/ExoPlayer local playback + `MusicPlayerCard` on `HomeScreen.kt` |
| **Emergency Assistance** | **Implemented & Tested** | Trusted contacts CRUD + `EmergencyAssistCard` wired into `HomeScreen.kt` using `ACTION_DIAL` (never silently places calls) |
| **Payment Safety** | **Implemented & Tested** | Deterministic EN/HI/KN detector blocks financial commands before the LLM and logs `pending_review` only |
| **Interactive Product Demo (`/demo`)** | **Implemented & Tested** | Public, isolated 6-step walkthrough with zero backend side effects |
| **Live Auto/Cab Fares (ONDC/Beckn)** | **External Dependency** | `BecknMobilityProvider` adapter ready; awaits BAP onboarding & signing keys (never fakes prices) |
| **Push Notifications (FCM/APNs)** | **External Dependency** | Honestly reports `pending_no_push_provider` until provider credentials are configured |

---

## Architecture

```mermaid
flowchart LR
  Mother["Mother's Android App\nKotlin + Jetpack Compose"] -->|Voice / REST + JWT| API["FastAPI Backend\nOrchestrator & Safety Layer"]
  API -->|STT / Chat / TTS| Sarvam["Sarvam AI\nsaaras:v4 · 105b · bulbul:v3"]
  API -->|Text Fallback| Groq["Groq AI\nqwen/qwen3.8-27b"]
  API --> DB["PostgreSQL 16\nAlembic 0012_stage10a_safety"]
  Son["Son's Web Dashboard\nReact + TypeScript + Vite"] -->|HTTPS + JWT| API
  API -.->|Pending BAP Keys| Beckn["ONDC / Beckn Mobility"]
  API -.->|Pending Credentials| Push["FCM / APNs Push"]
```

- **Orchestrator & Safety Layer:** All consequential actions, consent checks, confirmation gates, payment blocks, and idempotency keys live deterministically in the backend — never delegated to an LLM.
- **Structured Tool Selection:** Separated from the warm spoken-companion prompt (`backend/app/providers/tool_selection.py`), raising Sarvam 20-task accuracy from **7/20 (35.0%)** to **19/20 (95.0%)** with **0 invalid JSON** and **0 safety violations**.

---

## Safety, Security & Privacy

- **Explicit confirmation** before rides, calls, or memory updates.
- **No automatic payments** — bill-pay/transfer requests are intercepted before the LLM and recorded as `pending_review`.
- **Safe emergency dialer** — uses `ACTION_DIAL`; `dialer_opened` records `contact_attempted`, never falsely claiming `contact_connected`.
- **Mother-controlled consent** — granular sharing flags; cross-family access verified blocked across conversations, activity, travel, music, reminders, and safety.
- **Production hardening** — HTTP security headers (`nosniff`, `DENY`, `no-referrer`, `Permissions-Policy`), `X-User-Id` strictly disabled in production, strong `AUTH_JWT_SECRET` enforced, SHA-256 hashed single-use pairing tokens.
- **Medication safety** — Sakhie never prescribes medicine, identifies unknown pills, or changes dosages.
- **Demo isolation** — `/demo` runs 100% on client-side state with zero network calls.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Android | Kotlin, Jetpack Compose, Material 3, OkHttp, Media3/ExoPlayer, WorkManager, ZXing |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, httpx |
| Database | PostgreSQL 16 (Docker Compose locally; RDS PostgreSQL for AWS) |
| Dashboard | React 18, TypeScript, Vite, Lucide icons, Framer Motion, QRCode |
| AI Providers | Sarvam AI (`saaras:v4`, `sarvam-105b-conversations`, `bulbul:v3`), Groq (`qwen/qwen3.8-27b` fallback) |
| Testing & CI | Pytest, Vitest, Testing Library, Gradle JUnit, GitHub Actions |

---

## Verification Evidence

| Suite / Check | Result |
|---|---|
| Backend regression suite (`pytest -q`) | **104 passed** (Stage 14) |
| Dashboard tests (`npm test -- --run`) | **10 files / 18 passed** (Stage 13) |
| Dashboard build (`tsc --noEmit && vite build`) | **Passed** |
| Android unit tests & APK (`testDebugUnitTest assembleDebug`) | **`BUILD SUCCESSFUL`** |
| Live E2E Mother Simulator (PostgreSQL + Sarvam EN/HI/KN) | **17/17 passed** (Stage 11) |
| Live Pairing & Concurrent Replay Race | **16/16 passed**, `[201, 409]` (Stage 11B) |
| Repository secret scan | **Clean** (zero `.env`, keys, or keystores tracked) |

See [bench/SUMMARY.md](bench/SUMMARY.md), [docs/stage11_agent_test_results.md](docs/stage11_agent_test_results.md), [docs/stage11b_pairing_verification.md](docs/stage11b_pairing_verification.md), and [docs/production_verification.md](docs/production_verification.md).

---

## Deployment Status (AWS)

Production architecture, deployment, rollback, and CI are fully prepared:
- [docs/aws_architecture.md](docs/aws_architecture.md) — ECS Fargate + ECR + RDS PostgreSQL 16 + ALB/ACM + S3/CloudFront + Secrets Manager + CloudWatch
- [docs/aws_deployment.md](docs/aws_deployment.md) — step-by-step reproducible commands and rollback procedure
- [docs/environment-variables.md](docs/environment-variables.md) — complete environment reference (names & descriptions only)
- [docs/release_checklist.md](docs/release_checklist.md) — final Stage 15 checklist

> **Honest status:** Live AWS resource provisioning has **not** been executed from this workstation because the AWS CLI is not installed and no AWS credentials are configured. No fake deployment URLs are listed.

---

## Local Development

```bash
# 1. Clone and configure
git clone https://github.com/harshithGowda735/Sakhie.git
cd Sakhie
cp .env.example .env   # Add SARVAM_API_KEY (and optional GROQ_API_KEY / GROQ_MODEL)

# 2. Start PostgreSQL + FastAPI backend
docker compose up -d --build
docker compose exec -T backend alembic upgrade head
curl http://localhost:8000/health

# 3. Start the Son's Web Dashboard (including public /demo)
cd dashboard
npm ci
npm run dev            # http://localhost:5173  (demo at /demo)

# 4. Run tests
cd ../backend && pytest -q
cd ../dashboard && npm test -- --run && npm run build
```

For Android, open `android/` in Android Studio or build via Gradle with `-PSAKHIE_API_BASE_URL=http://<YOUR_LAN_IP>:8000`.

---

## Repository Structure

```text
Sakhie/
├── android/        # Mother's Kotlin + Jetpack Compose app
├── backend/        # FastAPI orchestrator, Sarvam/Groq providers, Alembic migrations, pytest
├── dashboard/      # Son's React + TypeScript web dashboard and public /demo
├── bench/          # Reproducible 20-task Sarvam vs Groq benchmark
├── tests/e2e/      # Live HTTP mother/son simulators (no ADB required)
├── docs/           # Architecture, AWS guides, verification reports, status
└── .github/workflows/ci.yml
```

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines. No license file is currently present in the repository — a license decision is pending.

---

*Technology should not make families feel farther apart. It should help them stay close.*
