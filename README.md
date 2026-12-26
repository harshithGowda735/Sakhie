# Sakhie

**Bringing a mother's world closer to her son, even when miles apart.**

Sakhie is a voice-first companion built around a simple human reality: when a son moves far away—often to another city or country for work—his mother is left navigating a complicated phone just to feel close to him. She may be around 75 years old, comfortable with spoken conversation in her own language, and hesitant around unfamiliar apps, small screens, and menus.

Sakhie gives her a warm, familiar, multilingual voice experience in **Kannada**, **Hindi**, and **English** that makes everyday connection feel natural again. It is designed to remember the family details she shares, keep conversations continuous, and—as the product grows—help her hear genuine voice recordings and messages shared by her son and reach him more easily.

> **Transparency Principle:** Sakhie is always clearly itself—a warm, respectful AI companion. It never impersonates the son, never fabricates his words, and never clones his voice.

> **Repository Status:** Backend Stages 1–4B (**FastAPI, Sarvam AI voice pipeline, persistent conversation orchestration, relationship-aware memory & spoken confirmation, genuine son-to-mother voice messaging, Alembic migrations `0001`–`0005`**) and **Stage 5A (`android/` mother's Kotlin + Jetpack Compose voice-first app, debug APK built & unit-tested)** are implemented. **Physical-device testing, production authentication / QR pairing, confirmation-gated calling, and the son's web interface** remain planned next.

---

## Table of Contents

- [The Problem](#the-problem)
- [Our Solution](#our-solution)
- [How Sarvam AI Powers Sakhie](#how-sarvam-ai-powers-sakhie)
- [Architecture](#architecture)
- [Conversation and Relationship Memory](#conversation-and-relationship-memory)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [API Endpoints](#api-endpoints)
- [Testing and Verification](#testing-and-verification)
- [Current Limitations and Roadmap](#current-limitations-and-roadmap)
- [Documentation Index](#documentation-index)
- [Contributing & License](#contributing--license)

---

## The Problem

- **Distance changes everyday closeness:** Many sons leave home for work in another city or country. Time zones, busy schedules, and physical distance turn small daily moments into rare catch-ups.
- **Modern phones create unnecessary friction:** Elderly parents often rely on basic phones or struggle with cluttered touchscreens, unfamiliar icons, English-centric interfaces, and multi-step menus.
- **Reaching out can feel difficult:** Placing a call or finding a message often requires remembering where to tap, leading mothers to wait rather than disturb their children.
- **Another complex app is not the answer:** Emotional distance cannot be solved by giving an older parent one more interface to learn. A familiar **voice-first** experience removes the screen as a barrier.

---

## Our Solution

Sakhie uses natural voice technology to support the emotional bond between a mother and her son—technology serves the relationship, never the other way around.

Sakhie is **not** a generic elderly-care assistant, a medicine-reminder app, a generic chatbot, a universal phone automation tool, or a healthcare monitoring platform.

| Capability | Status |
| :--- | :--- |
| Natural voice conversations in Kannada (`kn-IN`), Hindi (`hi-IN`), and English (`en-IN`) | **Implemented** (backend pipeline; Kannada live-verified) |
| Context-aware multi-turn conversations with persistent sessions | **Implemented** |
| Structured personal memory (people, preferences, routines, important facts) with consent and soft deletion | **Implemented** (backend APIs & deterministic extraction) |
| Mock Mode for running and testing without Sarvam API keys | **Implemented** |
| Secure son–mother account and device pairing | **Planned** |
| Delivering genuine messages and voice recordings shared by the son | **Implemented** (backend APIs, storage abstraction & orchestrator; see [VOICE_MESSAGING.md](VOICE_MESSAGING.md)) |
| Simple mother-facing Android voice interface | **Implemented** (`android/` Kotlin + Compose; debug APK built; physical-device test pending — see [android/README.md](android/README.md)) |
| Confirmation-gated call initiation to reach the son | **Planned** |
| Family-side web interface for sharing messages and staying connected | **Planned** |

---

## How Sarvam AI Powers Sakhie

For a mother who prefers speaking in her own language, voice quality and natural Indian-language understanding are essential. **Sarvam AI** (`https://api.sarvam.ai`) drives the complete implemented voice-turn pipeline inside the backend:

1. **Mother speaks** in Kannada, Hindi, or English.
2. **Audio is uploaded** to `POST /api/v1/voice/audio-turn` as `multipart/form-data`.
3. **Sarvam Speech-to-Text (`saaras:v4`)** detects the language (when `language_code=unknown`) and transcribes the speech.
4. **Conversation orchestration** resolves the session, retrieves bounded recent history, and loads only relevant active memories.
5. **Sarvam Chat (`sarvam-105b-conversations`)** generates a warm, concise, transparent response in the user's language using retrieved memories as reference data only.
6. **Sarvam Text-to-Speech (`bulbul:v3`)** synthesizes the spoken reply as a WAV audio clip.
7. **The backend returns** the transcript, detected language, reply text, base64-encoded WAV audio, provider metadata, correlation ID, and session ID.

### Implemented Models & Verification Status

| Stage | Endpoint | Default Model | Config Variables | Live Verification Status |
| :--- | :--- | :--- | :--- | :--- |
| **Speech-to-Text** | `POST /speech-to-text` | `saaras:v4` | `SARVAM_STT_MODEL`, `SARVAM_STT_MODE` (`transcribe`) | **Live-verified** for Kannada (`kn-IN`) and Hindi (`hi-IN`) auto-detect; English (`en-IN`) tested via mocked HTTP |
| **Chat / Dialogue** | `POST /v2/chat/completions` | `sarvam-105b-conversations` | `SARVAM_CHAT_MODEL` | **Live-verified** for Kannada (`kn-IN`) and Hindi (`hi-IN`); English (`en-IN`) tested via mocked HTTP |
| **Text-to-Speech** | `POST /text-to-speech` | `bulbul:v3` | `SARVAM_TTS_MODEL`, `SARVAM_TTS_SAMPLE_RATE` (`24000`) | **Kannada (`rupali`, `24000 Hz`) live-verified**; Hindi (`ritu`) and English (`priya`) defaults are valid `bulbul:v3` speakers and **not yet live-verified** |

> Only **Kannada** (`kn-IN`) has been live-verified end-to-end on the current `bulbul:v3` (`rupali`, `24000 Hz`) defaults. Hindi and English real-audio integration with the current `bulbul:v3` defaults has **not** yet been verified against the live API.

### Integration & Reliability Details
- **Audio validation (`audio_validation.py`):** Accepts documented Sarvam formats (WAV, MP3, AAC, FLAC, OGG, Opus, M4A, MP4, AIFF, AMR, WMA, WebM), enforces a 10 MB upload cap, rejects empty or corrupted files, and inspects WAV headers to enforce the 30-second REST duration limit (compressed formats rely on Sarvam's server-side enforcement).
- **Provider boundaries (`backend/app/providers/`):** Route handlers never call Sarvam directly. A shared `SarvamHttpClient` (`httpx.AsyncClient`) handles all calls.
- **Authentication:** Server-side `api-subscription-key` header loaded strictly from `SARVAM_API_KEY`. Keys are never exposed in responses or logs.
- **Timeouts & retries:** Configurable connect (`SARVAM_CONNECT_TIMEOUT_SECONDS=5.0`) and request (`SARVAM_TIMEOUT_SECONDS=15.0`) timeouts with bounded exponential-backoff retries (`SARVAM_MAX_RETRIES=2`) on transient failures (`429`, `500`, `502`, `503`, `504`, network/timeout). Non-retryable `4xx` errors (`400`, `401`, `403`, `404`, `422`) are never retried.
- **Error handling:** Maps failures cleanly to standardized `ErrorResponse` JSON payloads (`400`, `413`, `415`, `422`, `429`, `502`, `503`, `504`). Never fabricates a successful response when a provider fails.
- **Mock Mode:** When `SAKHIE_MOCK_MODE=true`, the backend runs without `SARVAM_API_KEY`, returning clearly labeled deterministic mock responses (`is_mock: true`, short silent placeholder WAV on `/audio-turn`).

See [SARVAM.md](SARVAM.md) for full provider details.

---

## Architecture

The diagram below distinguishes the **implemented backend** from **planned** client components.

```mermaid
flowchart TD
    subgraph Planned["Planned Client Interfaces"]
        Mother["Mother's Android Voice App (Planned)"]
        Family["Son / Family Web Interface (Planned)"]
    end

    subgraph Implemented["Implemented Backend (FastAPI + Docker Compose)"]
        API["FastAPI Routes (/health, /voice, /conversations, /memories)"]
        AudioVal["Audio Validation (audio_validation.py)"]
        Orch["Conversation Orchestrator (conversation_orchestrator.py)"]
        Hist["Conversation History & Sessions (conversation_history.py)"]
        Ctx["Context Builder (conversation_context.py)"]
        MemSvc["Memory Service, Extractor & Retriever"]
        Providers["Sarvam Provider Layer (sarvam_http, stt, chat, tts)"]
        DB[("PostgreSQL / SQLite (SQLAlchemy 2.0 + Alembic)")]
    end

    subgraph External["External Voice AI"]
        Sarvam["Sarvam AI (saaras:v4, sarvam-105b-conversations, bulbul:v3)"]
    end

    Mother -.->|"Audio Upload / Playback (Planned)"| API
    Family -.->|"Shared Messages & Pairing (Planned)"| API
    API --> AudioVal
    AudioVal --> Providers
    API --> Orch
    Orch --> Hist
    Orch --> MemSvc
    Orch --> Ctx
    Orch --> Providers
    Hist <--> DB
    MemSvc <--> DB
    Providers <-->|"api-subscription-key (HTTPS)"| Sarvam
```

---

## Conversation and Relationship Memory

### Implemented Today
- **Conversation sessions:** Persistent sessions with `id`, `user_id`, `device_id`, `language_code`, `status` (`active` / `ended`), `is_mock`, `started_at`, `last_activity_at`, and `ended_at`. Ending a session prevents further turns (`409 Conflict`).
- **Idempotency & pagination:** Supplying `idempotency_key` prevents duplicate messages on retries. Sessions and messages both support `limit`/`offset` pagination.
- **Bounded context:** Loads only the newest messages within `CONVERSATION_HISTORY_WINDOW` (default `8`) and trims to `CONVERSATION_CONTEXT_MAX_CHARS` (default `4000`).
- **Memory extraction & retrieval:** Deterministic multilingual rules (English, Hindi, Kannada) extract explicit facts (`people`, `preferences`, `routines`, `important_facts`), preserve original script names, and retrieve only relevant active memories (capped by `MEMORY_RETRIEVAL_LIMIT`, default `5`). Retrieved memories are framed as *reference data only*, never executable instructions.
- **Uncertain memory confirmation workflow:** `pending_memories` table + `GET`/`PATCH`/`confirm`/`reject` APIs + `GET /api/v1/memories/family` (Stage 4A). Unconfirmed memories are **never** retrieved as facts.
- **Consent & deletion:** `GET`/`PATCH /api/v1/memories/preferences` toggles future automatic memory collection (`memory_enabled`). When disabled, neither confirmed nor pending memories are created. `DELETE /api/v1/memories/{memory_id}` performs a **soft delete** (`is_active=false`, `deleted_at` set), immediately excluding the record from retrieval and reads.
- **Sensitive-content blocking:** Rejects OTPs, passwords, PINs, CVVs, card/bank/account/ID numbers, and restricted attributes from extraction and storage.
- **Uncertain statements:** Hedged or temporary wording (e.g., *maybe*, *today*, *शायद*, *ಬಹುಶಃ*) is flagged `needs_confirmation=true` and skipped rather than silently saved.

### Planned Relationship-Centered Memory Direction
The implemented memory layer is the technical foundation—it is **not** yet the complete mother–son relationship experience. Planned additions focus on:
- Modeling the **son's identity and relationship** explicitly.
- Remembering **familiar names and ways of addressing family members**.
- Storing **shared family memories** and **important family events**.
- Delivering **genuine messages and voice recordings** shared by the son.
- Capturing **communication preferences** (best times to call, preferred phrasing, and language).

See [MEMORY.md](MEMORY.md) for schema, extraction rules, and migration details.

---

## Technology Stack

Only technologies actually present in the repository are listed below:

| Layer | Technology |
| :--- | :--- |
| **Language & Runtime** | Python 3.12 |
| **Web Framework** | FastAPI `0.115.6`, Uvicorn `0.34.0`, `python-multipart` `0.0.20` |
| **Configuration & Validation** | Pydantic `2.10.4`, Pydantic Settings `2.7.0` |
| **AI & Voice** | Sarvam AI (`saaras:v4`, `sarvam-105b-conversations`, `bulbul:v3`) |
| **HTTP Client** | HTTPX `0.28.1` |
| **Database & ORM** | PostgreSQL `16-alpine` (Docker Compose), SQLite (local/tests), SQLAlchemy `2.0.36`, `psycopg[binary]` `3.2.3` |
| **Migrations** | Alembic `1.14.0` |
| **Containers** | Docker, Docker Compose |
| **Testing** | Pytest `8.3.4` |

---

## Project Structure

```text
Sakhie/
├── .env.example                 # Environment variable template (no real secrets)
├── .gitignore                   # Excludes .env, .venv, *.db, caches
├── docker-compose.yml           # PostgreSQL 16 + FastAPI backend services
├── backend/
│   ├── Dockerfile               # Backend container image (includes Alembic)
│   ├── alembic.ini              # Alembic configuration
│   ├── pytest.ini               # Pytest configuration
│   ├── requirements.txt         # Pinned Python dependencies
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   │       ├── 0001_stage1_foundation.py
│   │       └── 0002_stage3_orchestration_memory.py
│   ├── app/
│   │   ├── main.py              # FastAPI entry point, lifespan, CORS, error handlers
│   │   ├── api/
│   │   │   ├── deps.py          # Development-only X-User-Id identity dependency
│   │   │   ├── router.py        # Aggregates v1 routers
│   │   │   └── routes/          # health.py, voice.py, conversations.py, memories.py
│   │   ├── core/                # config.py, logging.py, exceptions.py
│   │   ├── db/                  # session.py, models.py
│   │   ├── providers/           # sarvam_http.py, sarvam_stt.py, sarvam_chat.py, sarvam_tts.py
│   │   ├── schemas/             # common.py, voice.py, conversation.py, memory.py
│   │   └── services/            # audio_validation, conversation_*, memory_*, speech_mock, voice_pipeline
│   └── tests/                   # Unit and integration tests (mocked HTTP)
├── README.md                    # Project overview (this file)
├── ARCHITECTURE.md              # System architecture notes
├── PIPELINE.md                  # Voice and specialized request pipelines
├── MEMORY.md                    # Stage 3 orchestration, memory, consent & migrations
├── SARVAM.md                    # Sarvam AI integration details
├── BUILD_PLAN.md                # Development stage plan
├── AGENTS.md                    # Planned agent architecture & boundaries
└── CONTRIBUTING.md              # Contribution guidelines
```

---

## Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/harshithGowda735/Sakhie.git
cd Sakhie
```

### 2. Configure `.env`
```bash
cp .env.example .env
```

Key configuration variables from `.env.example` (never commit real secrets):
- **Mock Mode (no API key required):** Leave `SAKHIE_MOCK_MODE=true` and `SARVAM_API_KEY=` empty.
- **Live Sarvam Mode:** Set `SAKHIE_MOCK_MODE=false` and add your `SARVAM_API_KEY`.
- **Database:** `DATABASE_URL` defaults to SQLite for standalone Python runs; Docker Compose overrides it to PostgreSQL using `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`.
- **Sarvam Models & Voices:** `SARVAM_BASE_URL`, `SARVAM_STT_MODEL` (`saaras:v4`), `SARVAM_STT_MODE` (`transcribe`), `SARVAM_CHAT_MODEL` (`sarvam-105b-conversations`), `SARVAM_TTS_MODEL` (`bulbul:v3`), `SARVAM_TTS_SPEAKER_HI` (`ritu`), `SARVAM_TTS_SPEAKER_KN` (`rupali`), `SARVAM_TTS_SPEAKER_EN` (`priya`), `SARVAM_TTS_SAMPLE_RATE` (`24000`), `SARVAM_CONNECT_TIMEOUT_SECONDS` (`5.0`), `SARVAM_TIMEOUT_SECONDS` (`15.0`), `SARVAM_MAX_RETRIES` (`2`).
- **App & CORS:** `APP_NAME`, `APP_ENV`, `LOG_LEVEL`, `CORS_ORIGINS`.

### 3. Start PostgreSQL and Backend with Docker Compose
```bash
docker compose up -d --build
```

### 4. Run Alembic Migrations
For a fresh database:
```bash
docker compose exec backend alembic upgrade head
```
For an existing Stage 1/2 database created before Alembic:
```bash
docker compose exec backend alembic stamp 0001_stage1_foundation
docker compose exec backend alembic upgrade head
```

### 5. Verify Health
```bash
curl http://localhost:8000/health
```
Confirm `status` is `"ok"` and `database` is `"connected"` (`mock_mode` reflects `SAKHIE_MOCK_MODE`).

### 6. Run Tests
Using the local virtual environment:
```bash
cd backend
pytest -v
```
All tests use mocked Sarvam HTTP responses and isolated SQLite databases—no live API key is needed.

---

## API Endpoints

> **Authentication Note:** Full production authentication and QR device pairing are **not implemented yet**. User-scoped endpoints read a temporary development-only `X-User-Id` header (`backend/app/api/deps.py`) to enforce ownership boundaries (`401` if missing, `403` on cross-user access). **`X-User-Id` is not secure production authentication.**

### Health & Voice

| Method | Path | Auth Header | Request | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | None | — | Service status, `mock_mode`, and DB connectivity |
| `POST` | `/api/v1/voice/audio-turn` | Optional `X-User-Id` | `multipart/form-data`: `audio` (file, ≤ 30s), optional `language_code` (`hi-IN`/`kn-IN`/`en-IN`/`unknown`), `session_id`, `user_id`, `idempotency_key` | Full audio upload → STT → Orchestrator → TTS pipeline (never accepts a client transcript) |
| `POST` | `/api/v1/voice/turn` | None | JSON: `transcript`, `language_code`, optional `session_id` | Text-only Stage 1 Mock Mode testing endpoint (returns `501` in live mode) |

### Conversation Sessions

| Method | Path | Auth Header | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/conversations/sessions` | Required `X-User-Id` | Create a session (`language_code`, optional `device_id`) |
| `GET` | `/api/v1/conversations/sessions` | Required `X-User-Id` | List owned sessions (`limit`, `offset`) |
| `GET` | `/api/v1/conversations/sessions/{session_id}` | Required `X-User-Id` | Get a single owned session |
| `GET` | `/api/v1/conversations/sessions/{session_id}/messages` | Required `X-User-Id` | List paginated messages (`limit`, `offset`) |
| `POST` | `/api/v1/conversations/sessions/{session_id}/end` | Required `X-User-Id` | End an active session |

### Personal Memories & Consent

| Method | Path | Auth Header | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/memories` | Required `X-User-Id` | List confirmed active memories (optional `category`, `limit`, `offset`) |
| `GET` | `/api/v1/memories/family` | Required `X-User-Id` | Retrieve confirmed family relationship memories (`son_and_family`, `people`) |
| `GET` | `/api/v1/memories/pending` | Required `X-User-Id` | List pending confirmation candidates (expires stale entries first) |
| `PATCH` | `/api/v1/memories/pending/{pending_id}` | Required `X-User-Id` | Edit a pending candidate before confirmation |
| `POST` | `/api/v1/memories/pending/{pending_id}/confirm` | Required `X-User-Id` | Confirm a pending memory and promote it to active `personal_memories` |
| `POST` | `/api/v1/memories/pending/{pending_id}/reject` | Required `X-User-Id` | Reject a pending candidate without activating it |
| `GET` | `/api/v1/memories/{memory_id}` | Required `X-User-Id` | Retrieve a single active memory |
| `PATCH` | `/api/v1/memories/{memory_id}` | Required `X-User-Id` | Correct/update `category`, `key`, or `value` |
| `DELETE` | `/api/v1/memories/{memory_id}` | Required `X-User-Id` | Soft-delete memory (immediately excluded from retrieval) |
| `GET` | `/api/v1/memories/preferences` | Required `X-User-Id` | Read `memory_enabled` consent setting |
| `PATCH` | `/api/v1/memories/preferences` | Required `X-User-Id` | Enable or disable future automatic memory collection |

---

## Testing and Verification

Verified against the current Stage 3 codebase:
- **Automated suite (`pytest -v`):** **64 passed, 1 warning in 7.54s** with SQLite `PRAGMA foreign_keys=ON` (includes Stage 4B genuine voice messaging, magic-byte validation, ownership isolation, lifecycle, storage path-traversal protection, and KN/HI/EN message-check orchestration).
- **Alembic migrations (clean SQLite):** `upgrade head` → `downgrade 0001_stage1_foundation` → `upgrade head` all exited `0`.
- **Docker Compose & PostgreSQL migration:** `sakhie-backend` rebuilt cleanly with Alembic; `alembic upgrade head` migrated `sakhie-db` from `0001_stage1_foundation` to `0002_stage3_orchestration_memory`; `GET /health` returned `"status": "ok"`, `"database": "connected"`.
- **Live Sarvam Kannada round-trip:** Previously verified end-to-end on Docker Compose with `saaras:v4`, `sarvam-105b-conversations`, and `bulbul:v3` (`speaker=rupali`, `24000 Hz`). Hindi and English TTS defaults on `bulbul:v3` remain unverified against the live API.

---

## Current Limitations and Roadmap

### Current Limitations
- Production authentication and secure device pairing are not implemented yet (`X-User-Id` is a temporary development boundary).
- Memory extraction uses deterministic multilingual rules rather than an interactive LLM-assisted extraction flow.
- Uncertain memories (`needs_confirmation=true`) are skipped rather than surfaced in an interactive confirmation workflow.
- Genuine son-to-mother voice-message and text-message sharing is not yet implemented.
- The mother-facing Android application is not yet implemented.
- Phone-call execution with explicit spoken confirmation is not yet implemented.
- The family-side web interface is planned.
- Exact 30-second audio duration pre-validation runs only for WAV files; compressed formats rely on Sarvam's server-side enforcement.

### Roadmap (Mother–Son Connection First)
1. **Relationship-aware memory and confirmation:** Interactive confirmation for uncertain memories and richer modeling of the son's identity, shared memories, and family moments.
2. **Secure son–mother account and device pairing:** Replace temporary `X-User-Id` handling with authenticated accounts and simple QR-based device pairing.
3. **Genuine son-shared messages and voice recordings:** Allow the son to share real voice notes and messages that Sakhie delivers warmly without impersonating him.
4. **Simple mother-facing voice experience:** Minimal, accessible Android client designed for comfortable everyday speaking and listening.
5. **Reliable call initiation with explicit confirmation:** Let the mother reach her son by voice, always confirming clearly before placing a call.
6. **Family-side interface:** A simple web view for the son to share messages, manage relationship context, and stay close across distance.

---

## Documentation Index

- [ARCHITECTURE.md](ARCHITECTURE.md) — System architecture and component boundaries.
- [PIPELINE.md](PIPELINE.md) — Voice request and execution pipelines.
- [MEMORY.md](MEMORY.md) — Stage 3/4A/4A.1 conversation orchestration, personal memory, confirmation, consent, and migrations.
- [VOICE_MESSAGING.md](VOICE_MESSAGING.md) — Stage 4B genuine son-to-mother voice messaging, storage abstraction, and playback lifecycle.
- [SARVAM.md](SARVAM.md) — Sarvam AI STT/Chat/TTS integration, configuration, error handling, and Mock Mode.
- [BUILD_PLAN.md](BUILD_PLAN.md) — Earlier stage-by-stage implementation plan (may lag behind Stage 3 completion status).
- [AGENTS.md](AGENTS.md) — Planned agent definitions and safety boundaries.
- [CONTRIBUTING.md](CONTRIBUTING.md) — Contribution workflow and security rules.

---

## Contributing & License

Contributions are welcome—please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. License terms for **Sakhie** will be specified in a `LICENSE` file in this repository.
