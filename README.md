# Sakhie

**Listens. Understands. Remembers. Protects. Keeps families connected.**

A voice-first AI companion that helps elderly parents use their Android smartphones naturally — while giving their families quiet reassurance and control through explicit, parent-owned consent.

- **Sakhie Android** — the mother's voice-first companion (`com.sakhie.mother`, Android 7.0+ / `minSdk 24`).
- **Sakhie Family** — the son's web dashboard (`Today`, `Connection`, `Record`, `Voice Notes`, `Reminders`, `Chats`, `Activity`, `Safety`, `Payments`, `Settings`, and public `/demo`).

[Watch product film](https://youtu.be/FIICPBF7RFY) · [A day with Maa](#a-day-with-maa) · [What it does](#what-it-does) · [By the numbers](#by-the-numbers) · [How it works](#how-it-works) · [Run it yourself](#run-it-yourself) · [Android phone](#put-it-on-a-real-android-phone) · [Benchmarks](docs/benchmarks.md)

---

## The problem

> *"Maa, did you take your medicine?"*
>
> *"Beta, mujhe phone chalana nahi aata. Tum hi bata do."*

Millions of families live across cities and countries. Their parents may own smartphones, yet everyday digital tasks — navigating cluttered apps, finding devotional music, keeping up with daily schedules, checking local travel, or calling family quickly — can still be frustrating.

Their children want to support them, without constantly interrupting their day or taking away their independence.

Sakhie bridges that distance with dignity, simplicity, and voice.

---

## What is Sakhie?

Sakhie is not just another chatbot that answers questions.

It is a coordinated voice-first system that understands what a mother wants, runs safe supported actions on her Android phone, remembers relevant family context, and shares consent-authorized activity with her family.

- **For Maa:** speak naturally in Kannada, Hindi, or English and get help using the phone.
- **For the son:** stay informed through **Sakhie Family** without constantly calling to check in.

The mother remains in control of every consequential action and every sharing permission.

---

## A day with Maa

Six real moments inside the Sakhie experience:

1. **Morning** — Maa greets Sakhie in Kannada, Hindi, or English. Sakhie responds warmly in her language, grounded in confirmed personal context.
2. **Medicine & routines** — A scheduled reminder fires via WorkManager and speaks gently on her phone. Her son manages the schedule from Sakhie Family, and Sakhie never says *"your son created this reminder."*
3. **Music** — Maa asks for a devotional bhajan. Sakhie resolves the music intent and surfaces `MusicPlayerCard` with large Play/Pause, Next, and Stop controls over local media.
4. **Travel** — Maa asks for an auto to the temple. Sakhie checks destination ambiguity, displays `TravelActionCard`, enforces explicit confirmation before any booking, and reports live provider availability honestly.
5. **Family** — Her son reviews consent-authorized conversations, reminders, and activity in **Sakhie Family**, or records a genuine voice note played as-is on her phone (never voice-cloned).
6. **Safety** — Maa asks for help or to call her son. `EmergencyAssistCard` opens the Android dialer (`ACTION_DIAL`) for her trusted contact without ever silently placing a call.

### Watch the product film

<p align="center">
  <a href="https://youtu.be/FIICPBF7RFY">
    <img src="https://img.youtube.com/vi/FIICPBF7RFY/maxresdefault.jpg" alt="Watch the Sakhie product film" width="400" />
  </a>
</p>

**▶ [Watch Sakhie on YouTube](https://youtu.be/FIICPBF7RFY)**

---

## What it does

| On Maa's phone, by voice | For the family, in Sakhie Family |
|---|---|
| Talks naturally in Kannada, Hindi, and English | Views her day through an activity timeline |
| Remembers relevant medicines, people, and routines | Reviews consent-authorized conversation history |
| Receives spoken reminders from son-managed schedules | Creates, edits, pauses, resumes, and cancels reminders |
| Asks for music and supported phone actions naturally | Sees relevant activity and honest action outcomes |
| Requests travel discovery and confirms before booking | Reviews travel requests and actual fare-source status |
| Receives safe explanations and emergency assistance | Manages trusted contacts and reviews safety events |
| Uses a simple QR code or short connection code to pair | Generates invitations and views consent permissions |

### Voice-first interaction
Powered by **Sarvam AI** (`saaras:v4` STT → `sarvam-105b-conversations` → `bulbul:v3` TTS, with Kannada speaker `rupali` live-verified at 24 kHz). Sakhie is verified in **Kannada (`kn-IN`)**, **Hindi (`hi-IN`)**, and **English (`en-IN`)**; Sarvam's underlying platform spans 10+ Indian languages as a future expansion path.

### Memory
Stores explicit, relationship-aware family context (e.g. son's name, shared memories, communication preferences) with a persistent pending-confirmation workflow so uncertain details are confirmed by the mother before becoming long-term memory.

### Reminders
The son schedules daily, weekday, or one-time reminders in **Sakhie Family**. Android syncs occurrences via `GET /api/v1/device/reminders/sync`, fires notifications via WorkManager, and speaks them naturally without leaking who created them.

### Phone actions
Supports voice-triggered local music controls (`Media3/ExoPlayer`) and `ACTION_DIAL` trusted-contact dialing. Sakhie does not claim universal control over arbitrary third-party apps.

### Travel
Provides multilingual intent detection, destination ambiguity clarification, and a strict confirmation state machine (`TravelActionCard`). Live auto/cab fares and booking remain **blocked** pending ONDC/Beckn BAP onboarding credentials — Sakhie never fabricates prices or bookings.

### Safety
Deterministic backend detectors block payment/bill-pay requests before the LLM (logging `pending_review` only), guard emergency requests against negated phrases (*"Don't call anyone"*), and never claim a call connected merely because the dialer opened.

### Family dashboard
Ten clean routes (`Today`, `Connection`, `Record`, `Voice Notes`, `Reminders`, `Chats`, `Activity`, `Safety`, `Payments`, `Settings`) plus a public, isolated `/demo` walkthrough.

---

## Product screenshots

Captured directly from the **Sakhie Family** web dashboard and the real **iQOO Z9 5G** Android device.

### Sakhie Family — Landing page & son's dashboard

<p align="center">
  <img src="docs/assets/web-landing-hero.png" alt="Sakhie Landing Page Hero" width="480" />
</p>
<p align="center"><em>Dark landing hero with the interactive <code>PhonePreview</code> cycling through Idle, Listening, Speaking, Reminder, and Story offer states.</em></p>

<p align="center">
  <img src="docs/assets/web-safety-boundaries.png" alt="Sakhie Safety Boundaries" width="480" />
</p>
<p align="center"><em>Safety boundaries surfaced directly on the public landing page: transparent AI, no voice payments, instant consent revocation, no medical advice.</em></p>

<p align="center">
  <img src="docs/assets/dashboard-reminders.png" alt="Sakhie Family Reminders" width="480" />
</p>
<p align="center"><em>Son-managed daily reminders — Sakhie speaks them naturally without mentioning who set them up.</em></p>

<p align="center">
  <img src="docs/assets/dashboard-qr-pairing.png" alt="Connect Mother's Phone QR Pairing" width="220" />
</p>
<p align="center"><em>Single-use QR code &amp; manual connection code — no email or password required for Maa.</em></p>

### The mother's Android experience (iQOO Z9 5G)

| Language Selection | QR Pairing (Kannada) | QR Pairing (Hindi) |
|:---:|:---:|:---:|
| <img src="docs/assets/android-language.jpg" alt="Language Selection" width="150" /> | <img src="docs/assets/android-pairing-kn.jpg" alt="QR Pairing Kannada" width="150" /> | <img src="docs/assets/android-pairing-hi.jpg" alt="QR Pairing Hindi" width="150" /> |
| *Large Kannada, Hindi, and English buttons.* | *Passwordless QR & connection-code onboarding.* | *Same simple flow in Hindi.* |

| Son's Voice Note (Kannada) | Devotional Music Playback |
|:---:|:---:|
| <img src="docs/assets/android-voice-note-kn.jpg" alt="Voice Note Kannada" width="150" /> | <img src="docs/assets/android-music.jpg" alt="Music Playback" width="150" /> |
| *Genuine 4s voice note played as-is (status: Played).* | *Krishna bhajan playing on the phone after a voice request.* |

---

## By the numbers

*Measured from our automated tests, live local runs, and reproducible benchmarks — methodology documented in [docs/benchmarks.md](docs/benchmarks.md).*

| Metric | Measured Result | Evidence |
|---|---|---|
| Backend regression suite (`pytest -q`) | **104 passed** (Stage 14) | `backend/tests/` |
| Dashboard test suite & build | **10 files / 18 passed**, `vite build` passed (Stage 13) | `dashboard/src/__tests__/` |
| Android unit tests & APK build | **`BUILD SUCCESSFUL`** (also manually tested on **iQOO Z9 5G**) | `android/app/build/outputs/apk/debug/app-debug.apk` |
| Live E2E Mother Simulator (PostgreSQL + Sarvam EN/HI/KN) | **17/17 passed** (Stage 11) | [docs/stage11_agent_test_results.md](docs/stage11_agent_test_results.md) |
| Live pairing & concurrent replay race | **16/16 passed**, `[201, 409]` (Stage 11B) | [docs/stage11b_pairing_verification.md](docs/stage11b_pairing_verification.md) |
| Sarvam 20-task structured tool benchmark | **19/20 (95.0%)**, 13/14 tool acc, 0 invalid JSON, **290 ms** median | [bench/SUMMARY.md](bench/SUMMARY.md) |
| Groq live fallback (`qwen/qwen3.8-27b`) | Broken-key HTTP 403 fallback verified (`385 ms`) | [bench/results.json](bench/results.json) |
| Repository secret scan | **Clean** (zero `.env`, keys, or keystores tracked) | Stage 15 audit |

---

## How it works

```mermaid
flowchart LR
  Maa["Mother's Voice\n(Android App)"] --> API["FastAPI Backend\nOrchestrator & Safety Gate"]
  API --> STT["Sarvam Saaras v4\n(STT)"]
  API --> Router["AI Provider Router\nMAIN: Sarvam · FALLBACK: Groq"]
  Router --> SarvamLLM["sarvam-105b-conversations"]
  Router --> GroqLLM["qwen/qwen3.8-27b\n(text fallback only)"]
  API --> TTS["Sarvam Bulbul v3\n(TTS)"]
  API --> DB["PostgreSQL 16\nAlembic 0012_stage10a_safety"]
  Son["Sakhie Family\n(React + TypeScript)"] -->|HTTPS + JWT| API
  API -.->|Pending BAP Keys| Beckn["ONDC / Beckn Mobility"]
  API -.->|Pending Credentials| Push["FCM / APNs Push"]
```

Every request passes through authentication, family authorization, and deterministic safety checks before any action proposal or response reaches the mother or the son's dashboard. Dashed arrows indicate external providers awaiting onboarding/credentials.

---

## One voice interaction, step by step

Example: *"Mujhe Hanuman bhajan sunna hai."*

```mermaid
sequenceDiagram
  actor Maa
  participant App as Android App
  participant API as FastAPI + Orchestrator
  participant STT as Sarvam Saaras v4
  participant LLM as Sarvam 105B (Groq Fallback)
  participant TTS as Sarvam Bulbul v3
  participant DB as PostgreSQL

  Maa->>App: Speaks in Hindi / Kannada / English
  App->>API: POST /api/v1/voice/audio-turn (JWT)
  API->>STT: Transcribe audio & detect language
  STT-->>API: Transcript + language code
  API->>API: Deterministic intent & safety checks
  API->>LLM: Generate reply / structured tool proposal
  LLM-->>API: Reply text (no repeat on fallback)
  API->>DB: Persist conversation & music action
  API->>TTS: Synthesize spoken WAV reply
  TTS-->>API: 24 kHz WAV audio
  API-->>App: Reply + audio + action payload
  App-->>Maa: Speaks reply & shows MusicPlayerCard
```

An AI reply is never treated as proof that a phone action succeeded: playback, dialer opening, and booking confirmations each report honest lifecycle states back to the backend.

---

## Memory and personalization

- **Relationship-aware memory** keeps confirmed family context (such as the son's name and location, shared memories, and language preferences) across separate conversation sessions.
- **Confirmation before saving:** uncertain extracted details enter a persistent pending-confirmation table (`pending_memories`) and are only promoted after explicit confirmation.
- **Privacy & consent:** memory is scoped strictly per user and protected by mother-controlled consent flags across every family dashboard endpoint.

---

## AI orchestration and the safety gate

### AI orchestration
- **Primary:** `MAIN_BRAIN=sarvam` (`sarvam-105b-conversations`), `SCREEN_AGENT=sarvam`.
- **Fallback:** `FALLBACK=groq` (`qwen/qwen3.8-27b`, text reasoning only; speech STT/TTS always stays on Sarvam).
- **Dedicated tool selection:** `backend/app/providers/tool_selection.py` separates strict JSON tool proposals from the warm spoken-companion prompt — raising Sarvam 20-task accuracy from **7/20 (35.0%)** to **19/20 (95.0%)** with **0 invalid JSON**.

### Safety gate
Safety rules are enforced in deterministic backend code and automated tests — never solely in prompts:

- **Medicine safety:** never prescribes medicine, identifies unknown pills, or modifies dosages.
- **Travel safety:** explicit confirmation required; expired quotes or >10% fare increases force re-confirmation; zero blind booking retries.
- **Payments:** bill-pay and transfer commands are intercepted before the LLM and recorded strictly as `pending_review`.
- **Emergency assistance:** uses `ACTION_DIAL`; `dialer_opened` transitions to `contact_attempted`, never falsely claiming `contact_connected`.

---

## Architecture poster

- System & AWS topology: [docs/aws_architecture.md](docs/aws_architecture.md)
- Full technical architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Voice request pipeline: [PIPELINE.md](PIPELINE.md)
- Memory architecture: [MEMORY.md](MEMORY.md)
- Production readiness & hardening: [docs/stage14_production_readiness.md](docs/stage14_production_readiness.md)

---

## Run it yourself

```bash
git clone https://github.com/harshithGowda735/Sakhie.git
cd Sakhie

cp .env.example .env   # Add SARVAM_API_KEY (optional: GROQ_API_KEY, GROQ_MODEL)

docker compose up -d --build
docker compose exec -T backend alembic upgrade head
```

Start the dashboard in a second terminal:

```bash
cd dashboard
npm ci
npm run dev
```

| Open | What it provides |
|---|---|
| `http://localhost:5173` | Sakhie Family web application |
| `http://localhost:5173/demo` | Isolated 6-step interactive product demo |
| `http://localhost:8000` | FastAPI backend service |
| `http://localhost:8000/health` | Health check (`mock_mode`, `database`) |
| `http://localhost:8000/docs` | OpenAPI / Swagger documentation |

Set `SAKHIE_MOCK_MODE=true` in `.env` to run locally without external API keys (returns clearly labelled mock placeholder responses).

---

## Configure the integrations

| Integration | Purpose | Key Environment Variables | Status |
|---|---|---|---|
| **Sarvam AI** | STT (`saaras:v4`), chat (`sarvam-105b-conversations`), TTS (`bulbul:v3`) | `SARVAM_API_KEY`, `SARVAM_TTS_SPEAKER_KN` | **Live & Verified** |
| **Groq** | Text-reasoning fallback (`qwen/qwen3.8-27b`) | `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_BASE_URL` | **Live & Verified** |
| **PostgreSQL** | Persistent users, sessions, memories, reminders, events | `DATABASE_URL`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | **Live & Verified** |
| **ONDC / Beckn Mobility** | Authorized auto/cab fare discovery & booking | `MOBILITY_BECKN_BAP_URI`, `MOBILITY_BECKN_API_KEY`, `MOBILITY_BECKN_SUBSCRIBER_ID` | **Pending BAP onboarding** |
| **FCM / APNs** | Real-time emergency push notifications | Not yet configured | **Pending credentials** (`pending_no_push_provider`) |

Full reference: [docs/environment-variables.md](docs/environment-variables.md).

---

## Put it on a real Android phone

- **Prerequisites:** Android Studio / Android SDK (`compileSdk 35`, `minSdk 24` — Android 7.0+).
- **Build & test:**
  ```bash
  cd android
  ./gradlew testDebugUnitTest assembleDebug -PSAKHIE_API_BASE_URL=http://<YOUR_LAN_IP>:8000
  ```
- **Output:** `android/app/build/outputs/apk/debug/app-debug.apk` (`com.sakhie.mother`, `versionName = 0.5.0`).
- **Onboarding:** Open **Sakhie** → tap **Scan QR Code** (or **Enter Connection Code**) from **Sakhie Family → Connection** — no email or password needed for Maa.
- **Device note:** Installed and manually tested on an **iQOO Z9 5G**.

---

## Repository map

```text
Sakhie/
├── android/                 # Mother's Kotlin + Jetpack Compose app (com.sakhie.mother)
├── backend/                 # FastAPI backend, Sarvam/Groq providers, Alembic, pytest
│   ├── alembic/versions/    # Migrations 0001 → 0012_stage10a_safety
│   ├── app/providers/       # sarvam_*, groq_chat, chat_router, tool_selection
│   └── tests/               # 104 automated pytest tests
├── dashboard/               # Sakhie Family React + TypeScript web app & /demo
├── bench/                   # Reproducible 20-task Sarvam vs Groq benchmark
├── tests/e2e/               # Live HTTP mother/son simulators (no ADB required)
├── docs/                    # Architecture, AWS guides, verification reports, assets/
└── .github/workflows/ci.yml # Automated backend pytest & dashboard build CI
```

---

## How it was built

Sakhie grew incrementally on `main` across clear engineering milestones:

1. **Backend & Sarvam voice foundation** — FastAPI, PostgreSQL, SQLAlchemy, live `saaras:v4` + `sarvam-105b-conversations` + `bulbul:v3` round-trip.
2. **Relationship-aware memory & genuine voice notes** — persistent pending-confirmation workflow and original son-to-mother audio storage.
3. **Android app & Sakhie Family dashboard** — Kotlin + Compose mother app paired with React + TypeScript caregiver web app.
4. **Security, QR pairing & consent** — JWT rotation, passwordless single-use QR/code onboarding (`[201, 409]` concurrent race verified), and granular mother-owned consent.
5. **Music, travel, reminders & emergency assistance** — Media3 local music controls, safe ONDC/Beckn mobility adapter, son-managed reminders with natural speech validation, and `ACTION_DIAL` trusted-contact assistance.
6. **Provider routing, `/demo` & production hardening** — Groq text fallback, separated JSON tool-selection prompt, isolated 6-step `/demo`, HTTP security headers, AWS deployment guide, and GitHub Actions CI.

---

## Technology stack

| Layer | Technologies |
|---|---|
| **Android** | Kotlin, Jetpack Compose, Material 3, OkHttp, Media3/ExoPlayer, WorkManager, ZXing |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, httpx |
| **Database** | PostgreSQL 16 (Docker Compose locally; Amazon RDS PostgreSQL for AWS) |
| **AI & Voice** | Sarvam AI (`saaras:v4`, `sarvam-105b-conversations`, `bulbul:v3`), Groq (`qwen/qwen3.8-27b` fallback) |
| **Dashboard** | React 18, TypeScript, Vite, Lucide icons, Framer Motion, QRCode |
| **Infrastructure** | Docker, Docker Compose, GitHub Actions, AWS architecture blueprint ([docs/aws_deployment.md](docs/aws_deployment.md)) |
| **Testing** | Pytest, Vitest, Testing Library, Gradle JUnit, live HTTP E2E simulators |

---

## Final status and limitations

| Component | Status |
|---|---|
| **Sarvam AI** (`saaras:v4`, `105b`, `bulbul:v3`) | **Live & Verified** |
| **Groq fallback** (`qwen/qwen3.8-27b`) | **Live & Verified** (free-tier burst hits HTTP 429) |
| **PostgreSQL 16 & Alembic** (`0012_stage10a_safety`) | **Live & Verified** |
| **Mother's Android app** (`com.sakhie.mother`) | **Built, Unit-Tested & Tested on iQOO Z9 5G** |
| **Sakhie Family dashboard & `/demo`** | **Built & Tested** (10 files / 18 passed) |
| **AWS deployment** | **Production Architecture & CI Ready** ([docs/aws_deployment.md](docs/aws_deployment.md)) |
| **ONDC / Beckn mobility** | **Adapter & Safe Booking State Machine Implemented** |
| **FCM / APNs push notifications** | **Event Pipeline & Status Tracking Implemented** |

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

---

**A little more independence for Maa. A little more peace of mind for the family.**

Technology should not make families feel farther apart. It should help them stay connected.
