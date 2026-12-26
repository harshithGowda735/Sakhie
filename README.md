# Sakhie

**Listens. Understands. Remembers. Keeps families connected.**

A voice-first AI companion that helps elderly parents independently use their Android smartphones — while keeping their families connected, informed, and reassured through explicit, parent-controlled consent.

- **Sakhie Android** — the mother's voice-first companion (`com.sakhie.mother`, Android 7.0+ / `minSdk 24`).
- **Sakhie Family** — the son's responsive web dashboard (`Today`, `Connection`, `Record`, `Voice Notes`, `Reminders`, `Chats`, `Activity`, `Safety`, `Payments`, `Settings`, and public `/demo`).

![Stage 15](https://img.shields.io/badge/stage-15%20final-2F6B22)
![Backend Tests](https://img.shields.io/badge/backend%20pytest-104%20passed-2F6B22)
![Dashboard Tests](https://img.shields.io/badge/dashboard%20vitest-18%20passed-2F6B22)
![Android Build](https://img.shields.io/badge/android%20gradle-build%20successful-2F6B22)
![Languages](https://img.shields.io/badge/verified%20languages-KN%20%7C%20HI%20%7C%20EN-55605A)

[Architecture](#how-it-works--architecture) · [By the numbers](#by-the-numbers--engineering-evidence) · [Run locally](#run-sakhie-locally) · [AWS blueprint](#production-deployment-aws) · [Interactive demo](#sakhie-family--the-sons-dashboard)

---

## The problem

> *"Beta, yeh phone mujhse nahi chalta."*
>
> *"Don't worry, Maa. Just speak to Sakhie."*

An elderly mother has a smartphone, yet everyday tasks — navigating cluttered apps, playing a favourite bhajan, tracking medicine times, checking local travel, or calling her son quickly — still require remembering fragile sequences of taps and menus.

Her son lives in another city or country. He wants her to be independent, not dependent on constant tech-support calls — and he wants quiet reassurance that her day is going smoothly.

Sakhie bridges that distance with dignity, simplicity, and consent.

---

## What Sakhie actually is

Sakhie is not another generic chatbot.

It is a coordinated voice-first system combining natural multilingual speech, structured action orchestration, deterministic safety guardrails, local Android execution, persistent family memory, and a consent-gated caregiver dashboard:

```text
Mother speaks → Sarvam processes speech → FastAPI understands intent
→ deterministic policy & safety checks → Android performs authorized action
→ PostgreSQL persists result → Sakhie Family updates
```

---

## A day with Maa

1. **Morning** — Mother greets Sakhie in Kannada, Hindi, or English and hears a warm spoken response grounded in confirmed personal context.
2. **Reminders** — A gentle spoken reminder fires on her phone (managed by her son on the web, spoken naturally without exposing who scheduled it).
3. **Music** — Mother asks for a devotional song; Sakhie resolves the music intent and surfaces `MusicPlayerCard` with large Play/Pause, Next, and Stop controls.
4. **Travel** — Mother asks for an auto to the temple; Sakhie checks destination ambiguity, surfaces `TravelActionCard`, enforces explicit confirmation before any booking, and reports provider availability honestly.
5. **Family** — Her son opens **Sakhie Family** to review consent-authorized conversations, voice notes, reminders, and activity — or sends a genuine voice recording (never voice-cloned).
6. **Safety** — Mother asks for help; `EmergencyAssistCard` opens the Android dialer (`ACTION_DIAL`) for her trusted contact without ever silently placing a call.

---

## What it does

| On Maa's phone | For the family |
|---|---|
| Natural voice interaction in Kannada, Hindi, and English | Consent-gated conversation history with language & timestamps |
| Passwordless onboarding via QR code or short connection code | One-click **Connect Mother's Phone** QR + copyable code |
| Voice-driven local music controls (Media3 / ExoPlayer) | Family activity timeline with accurate execution statuses |
| Travel intent discovery with explicit confirmation gate | Travel request history with honest fare-source labels |
| Spoken reminders delivered via WorkManager + local TTS | Son-managed reminder CRUD, pause/resume/cancel & sync |
| Emergency assistance & trusted contact shortcuts (`ACTION_DIAL`) | Trusted contacts management & safety event history |
| Genuine voice note playback (original audio preserved) | Record, upload, replay & delivery-status tracking |

---

## By the numbers — Engineering evidence

Every figure below links directly to verified repository output:

| Metric | Result | Evidence |
|---|---|---|
| Backend regression suite (`pytest -q`) | **104 passed** | Stage 14 (`backend/tests/`) |
| Live E2E Mother Simulator (PostgreSQL + Sarvam EN/HI/KN) | **17/17 passed** | [docs/stage11_agent_test_results.md](docs/stage11_agent_test_results.md) |
| Live pairing & concurrent replay race | **16/16 passed**, `[201, 409]` | [docs/stage11b_pairing_verification.md](docs/stage11b_pairing_verification.md) |
| Sarvam 20-task structured tool benchmark | **19/20 (95.0%)**, 13/14 tool acc, 0 invalid JSON, **290 ms** median | [bench/SUMMARY.md](bench/SUMMARY.md) |
| Groq live fallback (`qwen/qwen3.8-27b`, HTTP 403 simulated broken Sarvam key) | **Verified**, `latency_ms=385` | [bench/results.json](bench/results.json) |
| Dashboard test suite & production build | **10 files / 18 passed**, `tsc --noEmit && vite build` passed | Stage 13 (`dashboard/src/__tests__/`) |
| Android unit tests & APK build | **`BUILD SUCCESSFUL`** (also installed & tested on **iQOO Z9 5G**) | `android/app/build/outputs/apk/debug/app-debug.apk` |
| Repository secret scan | **Clean** (zero `.env`, keys, or keystores tracked) | Stage 15 audit |

---

## How it works — Architecture

```mermaid
flowchart LR
  Mother["Mother's Android App\nKotlin + Jetpack Compose"] -->|HTTPS / REST + JWT| API["FastAPI Backend\nOrchestrator & Safety Layer"]
  API -->|STT / Chat / TTS| Sarvam["Sarvam AI\nsaaras:v4 · 105b · bulbul:v3"]
  API -->|Text Fallback| Groq["Groq AI\nqwen/qwen3.8-27b"]
  API --> DB["PostgreSQL 16\nAlembic 0012_stage10a_safety"]
  Son["Sakhie Family Web\nReact + TypeScript + Vite"] -->|HTTPS + JWT| API
  API -.->|BAP Keys Required| Beckn["ONDC / Beckn Mobility"]
  API -.->|Credentials Required| Push["FCM / APNs Push"]
```

### Single voice interaction lifecycle

```mermaid
sequenceDiagram
  actor Maa
  participant App as Android App
  participant API as FastAPI + Orchestrator
  participant STT as Sarvam Saaras v4
  participant LLM as Sarvam 105B (Groq Fallback)
  participant TTS as Sarvam Bulbul v3
  participant DB as PostgreSQL

  Maa->>App: Speaks in KN / HI / EN
  App->>API: POST /api/v1/voice/audio-turn (JWT)
  API->>STT: Transcribe audio & detect language
  STT-->>API: Transcript + language code
  API->>API: Deterministic safety & intent checks
  API->>LLM: Generate reply (or structured tool proposal)
  LLM-->>API: Reply text (auto-fallback on 429/5xx/401/timeout)
  API->>DB: Persist conversation & action records (idempotent)
  API->>TTS: Synthesize spoken response
  TTS-->>API: WAV audio (24 kHz)
  API-->>App: Reply text + audio + action payload
  App-->>Maa: Speaks reply & renders card
```

---

## The intelligence behind Sakhie

- **Speech Recognition:** Sarvam `saaras:v4` transcribes speech and detects language across Sakhie's verified languages — **Kannada (`kn-IN`)**, **Hindi (`hi-IN`)**, and **English (`en-IN`)**. Sarvam's underlying platform supports 10+ Indian languages, providing a clean path for future language expansion.
- **Conversation & Structured Tool Selection:** Sakhie separates its warm spoken-companion prompt from its strict JSON-only tool-selection prompt (`backend/app/providers/tool_selection.py`). Separating those two responsibilities raised Sarvam's 20-task benchmark score from **7/20 (35.0%)** to **19/20 (95.0%)** with **0 invalid JSON** and **0 safety violations**.
- **Provider Routing & Fallback:** `MAIN_BRAIN=sarvam`, `FALLBACK=groq` (`qwen/qwen3.8-27b`, text reasoning only), `SCREEN_AGENT=sarvam`, `USE_OPENAI=no`. On timeout, rate limit, server error, or auth error, `RoutedChatProvider` fails over to Groq without repeating already-spoken prefixes or executing any action twice. Speech (STT/TTS) always remains on Sarvam.
- **Speech Synthesis:** Sarvam `bulbul:v3` returns clear spoken audio (`rupali` live-verified for Kannada at 24,000 Hz).

---

## Safety is part of the architecture

Safety is enforced deterministically in the backend — never trusted solely to prompts:

- **Explicit confirmation** before rides, calls, or memory updates.
- **Zero automatic payments** — bill-pay/transfer requests are intercepted before the LLM and logged strictly as `pending_review`.
- **Safe emergency dialer** — uses `ACTION_DIAL`; opening the dialer records `contact_attempted`, never falsely claiming `contact_connected`.
- **Medicine safety** — Sakhie never prescribes medicine, identifies unknown pills, or changes dosages.
- **Passwordless, replay-safe QR pairing** — SHA-256 hashed single-use expiring tokens; concurrent onboarding verified `[201, 409]`.
- **Mother-controlled consent & isolation** — granular sharing flags; cross-family access verified blocked across every family endpoint.
- **HTTP security headers & production guards** — `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, strict `AUTH_JWT_SECRET` check, and `X-User-Id` disabled when `APP_ENV=production`.
- **Isolated `/demo` mode** — 100% client-side state with zero network calls and zero access to real family records.

---

## Sakhie Family — The son's dashboard

The React + TypeScript dashboard gives authorized family members calm, consent-respecting visibility across ten routes:

- **Today** — connection health, voice-note overview, quick actions.
- **Connection** — QR invitation generator, copyable manual connection code, consent readout.
- **Record / Voice Notes** — record genuine audio messages and track `sent → delivered → played`.
- **Reminders** — create, edit, pause/resume/cancel reminders and track delivery status.
- **Chats** — chronological consent-authorized conversation transcripts.
- **Activity** — timeline plus **Travel Requests** with honest fare-source labels.
- **Safety** — trusted contacts CRUD and help-request audit log.
- **Payments** — strict non-executing `pending_review` tracker.
- **Settings** — memory preferences and environment config.
- **Demo (`/demo`)** — standalone, resettable 6-step interactive walkthrough linking Mother's phone and Son's dashboard with zero real side effects.

---

## Run Sakhie locally

```bash
# 1. Clone and configure environment
git clone https://github.com/harshithGowda735/Sakhie.git
cd Sakhie
cp .env.example .env   # Add SARVAM_API_KEY (and optional GROQ_API_KEY / GROQ_MODEL)

# 2. Start PostgreSQL 16 + FastAPI backend
docker compose up -d --build
docker compose exec -T backend alembic upgrade head
curl http://localhost:8000/health

# 3. Start Sakhie Family web dashboard (includes public /demo)
cd dashboard
npm ci
npm run dev            # http://localhost:5173  (interactive demo: /demo)
```

- **Local backend:** `http://localhost:8000`
- **API docs:** `http://localhost:8000/docs`
- **Health check:** `http://localhost:8000/health`
- **Mock mode:** Set `SAKHIE_MOCK_MODE=true` in `.env` to run without API keys (returns deterministic placeholder speech/responses; clearly labelled `is_mock: true`).

---

## Production deployment (AWS)

Sakhie ships with a complete, cost-conscious AWS production blueprint, deployment guide, rollback steps, and GitHub Actions CI workflow:

- [docs/aws_architecture.md](docs/aws_architecture.md) — ECS Fargate + ECR + RDS PostgreSQL 16 + ALB/ACM + S3/CloudFront + Secrets Manager + CloudWatch
- [docs/aws_deployment.md](docs/aws_deployment.md) — reproducible build, migrate, deploy, verify, and rollback commands
- [docs/environment-variables.md](docs/environment-variables.md) — complete environment reference (names & descriptions only)
- [docs/release_checklist.md](docs/release_checklist.md) — Stage 15 release checklist
- [.github/workflows/ci.yml](.github/workflows/ci.yml) — automated backend pytest & dashboard build CI

> **Deployment status:** AWS provisioning commands are ready to execute, and live AWS deployment has not yet been run from this workstation because the AWS CLI is not installed and no AWS credentials are configured.

---

## Technology stack

| Layer | Technologies |
|---|---|
| **Android** | Kotlin, Jetpack Compose, Material 3, OkHttp, Media3/ExoPlayer, WorkManager, ZXing |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, httpx |
| **AI & Voice** | Sarvam AI (`saaras:v4`, `sarvam-105b-conversations`, `bulbul:v3`), Groq (`qwen/qwen3.8-27b` fallback) |
| **Database** | PostgreSQL 16 (Docker Compose locally; Amazon RDS PostgreSQL for AWS) |
| **Web Dashboard** | React 18, TypeScript, Vite, Lucide icons, Framer Motion, QRCode |
| **Infrastructure** | Docker, Docker Compose, GitHub Actions, AWS architecture blueprint |
| **Testing** | Pytest, Vitest, Testing Library, Gradle JUnit, live HTTP E2E simulators |

---

## Project structure

```text
Sakhie/
├── android/                 # Mother's Kotlin + Jetpack Compose app
├── backend/                 # FastAPI orchestrator, Sarvam/Groq providers, Alembic, pytest
├── dashboard/               # Sakhie Family React + TypeScript dashboard & /demo
├── bench/                   # Reproducible 20-task Sarvam vs Groq benchmark
├── tests/e2e/               # Live HTTP mother/son simulators (no ADB required)
├── docs/                    # Architecture, AWS guides, verification reports, status
└── .github/workflows/ci.yml # Automated CI for backend and dashboard
```

---

## Development, testing & contribution

```bash
# Backend
cd backend && pytest -q

# Dashboard
cd dashboard && npm test -- --run && npm run build

# Android
cd android && ./gradlew testDebugUnitTest assembleDebug
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines. No `LICENSE` file is currently present in the repository; a license decision is pending.

---

## Current status

| Component | Status |
|---|---|
| Sarvam AI (`saaras:v4`, `105b`, `bulbul:v3`) | **Live & Verified** |
| Groq fallback (`qwen/qwen3.8-27b`) | **Live & Verified** |
| PostgreSQL 16 & Alembic (`0012_stage10a_safety`) | **Live & Verified** |
| Mother's Android app (`com.sakhie.mother`) | **Built, Unit-Tested & Tested on iQOO Z9 5G** (`testDebugUnitTest assembleDebug`) |
| Sakhie Family dashboard & `/demo` | **Built & Tested** (10 files / 18 passed) |
| AWS live deployment | **Blueprint ready** (awaiting AWS CLI & credentials) |
| ONDC / Beckn mobility | **Adapter ready** (awaiting BAP onboarding & keys) |
| FCM / APNs push notifications | **Not configured** (`pending_no_push_provider`) |

---

**A little more independence for Maa. A little more peace of mind for the family.**

*Sakhie brings technology closer to the people who deserve to use it effortlessly.*
