# Sakhie

**Her phone. Her voice. Her independence.**

> *"Beta, yeh phone mujhse nahi chalta."*

**Sakhie** is a multilingual, voice-first AI phone companion designed to help elderly parents independently operate their Android smartphones through natural conversations in **Hindi**, **Kannada**, and **English**. Instead of forcing older adults to navigate small touch targets, nested menus, or English-only interfaces, Sakhie listens to natural speech, understands intent in context, validates safety and permissions, executes supported Android actions, remembers personal context, and keeps designated family members informed.

> **Repository Status:** Stages 1 (Backend Foundation & Mock Mode), 2 (Sarvam AI STT, Conversation & TTS pipeline), and 3 (Conversation Orchestration, Persistent Sessions, Personal Memory & Alembic Migrations) are **implemented and tested** (`45/45` pytest tests passing). End-to-end Kannada (`kn-IN`) voice round-trips are **live-verified** on Docker Compose using `saaras:v4`, `sarvam-105b-conversations`, and `bulbul:v3` (`speaker=rupali`, `24000 Hz`). Hindi and English `bulbul:v3` TTS defaults remain configurable and not yet live-verified. The Android application, phone automation, and Family Web Dashboard remain **planned**.

![Status](https://img.shields.io/badge/status-Stage%202%20backend%20implemented-blue)
![Languages](https://img.shields.io/badge/languages-Hindi%20%7C%20Kannada%20%7C%20English-teal)
![Voice%20AI](https://img.shields.io/badge/voice%20intelligence-Sarvam%20AI-orange)

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [Powered by Sarvam AI — Multilingual Voice Intelligence](#powered-by-sarvam-ai--multilingual-voice-intelligence)
- [Complete Sakhie System](#complete-sakhie-system)
- [System Architecture](#system-architecture)
- [How Sakhie Works](#how-sakhie-works)
- [Technology Stack](#technology-stack)
- [Privacy, Safety, and Trust](#privacy-safety-and-trust)
- [Development and Setup](#development-and-setup)
- [Project Evaluation and Roadmap](#project-evaluation-and-roadmap)
- [Documentation Index](#documentation-index)
- [Contributing & License](#contributing--license)

---

## Problem Statement

Everyday smartphone tasks—calling a relative, playing devotional music, booking a cab, or checking an SMS—are built around touch-heavy, English-centric interfaces that assume digital fluency. For elderly parents, this creates three compounding barriers:

1. **Interface friction:** Small tap targets, shifting app layouts, and multi-step menus turn routine tasks into sources of frustration and dependence.
2. **Language barriers:** Voice assistants and system prompts frequently struggle with natural Indian languages, regional phrasing, and code-mixed speech.
3. **Digital vulnerability & health anxiety:** Elderly users face targeted OTP and fake-KYC scams, while missed medicine doses and confusing health information create stress for both parents and caregivers.

---

## Powered by Sarvam AI — Multilingual Voice Intelligence

> **Integration Status:** **Implemented & tested** in `backend/app/providers/` and `POST /api/v1/voice/audio-turn`. Kannada (`kn-IN`) is **live-verified** with `bulbul:v3` (`rupali`, `24000 Hz`); Hindi (`ritu`) and English (`priya`) `bulbul:v3` TTS defaults are independently configurable and not yet live-verified. See [SARVAM.md](SARVAM.md) for full details.

Sarvam AI is the planned multilingual voice and language intelligence backbone of Sakhie, enabling elderly users to converse naturally in **Hindi (`hi-IN`)**, **Kannada (`kn-IN`)**, and **Indian English (`en-IN`)** without adapting how they speak.

### A. Speech Recognition Layer
- **Role:** Converts the elderly user's spoken audio captured on Android into normalized text via Sarvam AI's Speech-to-Text REST endpoint (`POST https://api.sarvam.ai/speech-to-text`, `multipart/form-data`, model `saaras:v4`).
- **Language Handling:** Explicitly supports `hi-IN`, `kn-IN`, and `en-IN`, as well as `unknown` for automatic language detection when the user switches languages or mixes phrases (`codemix` / `transcribe` output modes under `saaras:v4`).
- **Pipeline Entry:** The recognized transcript, detected language code, and session metadata are packaged into a typed Context Envelope for intent processing.
- **Audio, Quality & Latency Considerations:** The Android client applies basic silence/noise detection on short conversational turns (within the 30-second REST clip boundary). Low-confidence or noisy transcriptions trigger a polite spoken clarification prompt rather than guessing a consequential phone action.

### B. Language Understanding and Orchestration
- **Intent & Dialogue Processing:** Transcribed text enters the Conversation and Intent layer, which uses Sarvam AI's chat completions interface (`POST https://api.sarvam.ai/v2/chat/completions` with `sarvam-105b-conversations` / `sarvam-105b`) alongside short-term dialogue state and retrieved Personal Memory.
- **Structured Action Proposals:** Natural-language requests (e.g., *"Call my daughter"* or *"Play a bhajan"*) are converted into typed **Action Proposals** (`action_type`, `target_app_or_intent`, `parameters`, `requires_confirmation`).
- **Context Grounding:** Personal memory (family contact labels, preferred devotional content, frequent destinations) disambiguates underspecified requests before any action is proposed.
- **Clear Separation of Responsibilities:** Sarvam models handle multilingual speech recognition, conversational understanding, and response generation; **Sakhie's Orchestrator and Safety Layer** deterministically enforces Android permissions, confirmation gates, medication non-modification rules, and scam/symptom escalation. Sarvam never directly executes device actions or bypasses safety policies.

### C. Speech Generation Layer
- **Role:** Converts approved Sakhie responses and confirmation prompts into natural spoken audio via Sarvam AI's Text-to-Speech endpoint (`POST https://api.sarvam.ai/text-to-speech`, default model `bulbul:v3`, `24000 Hz`).
- **Language & Voice Selection:** Matches the spoken response language (`hi-IN`, `kn-IN`, or `en-IN`) to the user's detected or preferred language, returning base64-encoded WAV audio for clear playback on the Android device. Kannada (`rupali`) is live-verified with `bulbul:v3` at `24000 Hz`; Hindi (`ritu`) and English (`priya`) defaults are independently configurable and not yet live-verified.
- **Why Spoken Feedback Matters:** For elderly users who struggle with small text or reading on screens, clear spoken responses and spoken confirmation prompts eliminate visual guesswork.

### D. End-to-End Multilingual Interaction

```text
User speech
→ Sarvam speech recognition (saaras:v4)
→ Language and text processing
→ Intent understanding (sarvam-105b-conversations)
→ Context and memory retrieval
→ Action proposal
→ Safety and permission validation (Orchestrator & Safety Layer)
→ Android tool execution (Intents / Deep Links / Scoped Accessibility)
→ Sarvam speech generation (bulbul:v4-flash / bulbul:v3)
→ Spoken response
```

### E. Technical Integration Depth

```mermaid
flowchart LR
    Android["Android Client (Audio Capture & Playback)"] <-->|"HTTPS (Audio / Response)"| API["Backend API"]
    API -->|"POST /speech-to-text (saaras:v4)"| STT["Sarvam Speech Recognition"]
    STT -->|"Transcript + Language Code"| Orch["Orchestrator & Intent Layer"]
    Orch <-->|"POST /v2/chat/completions"| LLM["Sarvam Language Model"]
    Orch <-->|"Context & Rules"| MemSafety["Personal Memory & Safety Layer"]
    Orch -->|"Approved Response Text"| TTS["Sarvam Speech Generation"]
    TTS -->|"POST /text-to-speech (bulbul)"| API
```

| Engineering Concern | Planned Implementation Approach |
| :--- | :--- |
| **Audio Input / Output** | Android captures short conversational turns; backend returns base64 WAV audio from Sarvam TTS for playback. |
| **Backend Integration Boundaries** | All Sarvam API calls sit behind a `SpeechProvider` / `LLMProvider` adapter in the AI Backend; Android never calls Sarvam directly. |
| **Model & Language Configuration** | Configured via environment variables (`SARVAM_STT_MODEL=saaras:v4`, `SARVAM_TTS_MODEL=bulbul:v3`, `SARVAM_TTS_SPEAKER_KN=rupali`, `SARVAM_TTS_SAMPLE_RATE=24000`). |
| **Structured Intent Representation** | Typed JSON-serializable `ActionProposal` and `SafetyVerdict` contracts mediated by the Orchestrator. |
| **Conversation Context Management** | Ephemeral multi-turn session state for disambiguation and confirmation tracking, paired with durable Personal Memory. |
| **Latency & Timeout Handling** | Strict per-request HTTP timeouts so the user is never left waiting on a silent screen. |
| **Retry & Fallback Mechanisms** | Bounded retries on transient `5xx`/network errors; STT failures prompt the user to repeat, and TTS failures fall back to large-text display or on-device Android TTS. |
| **Secure API Key Management** | `SARVAM_API_KEY` stored server-side only and sent via `api-subscription-key` header; never committed to Git or logged. |
| **Mock Mode** | `SAKHIE_MOCK_MODE=true` swaps in deterministic local mock adapters so all flows run without API credentials. |

---

## Complete Sakhie System

> All capabilities below are **planned** and specified across [ARCHITECTURE.md](ARCHITECTURE.md), [PIPELINE.md](PIPELINE.md), and [AGENTS.md](AGENTS.md).

### Voice-First Phone Operation
- Natural multilingual conversations in Hindi, Kannada, and English.
- YouTube and devotional music (bhajan) playback.
- Family calling via permissioned dialer/call intents.
- Ride-booking assistance with destination pre-fill via supported deep links.
- Scoped Android intents, deep links, and explicitly opted-in accessibility workflows (Sakhie does not claim universal control over arbitrary third-party apps).
- Mandatory spoken confirmation before consequential actions.

### Personal Memory
- Stores family relationships, important people, and personal preferences.
- Tracks daily routines for context-aware conversations.
- Retrieves relevant context to resolve natural references and applies user- or caregiver-approved updates.

### Medicine Reminders
- Scheduled voice and local alarm reminders (cached locally for offline reliability).
- Gentle follow-up prompts when a reminder is missed.
- Family notifications when repeated doses are missed.
- Strict non-modification rule: never alters dosage or prescription instructions.

### Scam Protection
- Analyzes suspicious SMS or user-described calls/messages.
- Detects fake KYC notices, OTP harvesting, urgent payment pressure, and suspicious links.
- Explains risks in calm, plain language and alerts paired family members on high-risk events.

### Health Assistance
- Plain-language answers to basic health questions grounded in reliable sources.
- Strict medication safety boundaries (never recommends changing, skipping, or doubling doses).
- Red-flag symptom escalation advising urgent medical attention and offering to call a family member.

### Family Dashboard
- Daily activity timeline and medicine adherence status.
- Inspectable/editable personal memory graph.
- Natural-language "Ask" interface over recent family activity.
- Family alerts, daily summaries, remote task scheduling, and QR-based device pairing management.

---

## System Architecture

```mermaid
flowchart TD
    User["1. Elderly User's Android Application"] <-->|"Voice & Spoken Prompts"| API["3. Backend API"]
    API <-->|"STT / TTS / Language"| Sarvam["2. Sarvam AI Voice Processing"]
    API <--> Conv["4. Conversation & Intent Processing"]
    Conv <--> Orch["5. Agent Orchestration"]
    Orch <--> Mem["6. Personal Memory"]
    Orch <--> Safety["7. Safety & Permission Layer"]
    Safety -->|"Approved Action Descriptor"| Exec["8. Android Action Execution"]
    Exec -.->|"Status & Verification"| User
    Orch --> DB["9. Database & Event Storage"]
    DB <--> Dash["10. Family Web Dashboard"]
```

For detailed component responsibilities, memory design, QR device pairing, and failure handling, see [ARCHITECTURE.md](ARCHITECTURE.md) and [AGENTS.md](AGENTS.md).

---

## How Sakhie Works

### Journey 1: Playing a Bhajan (Kannada)

> **User:** *"ನನಗೆ ಒಂದು ಭಜನೆ ಹಾಕು."* ("Play a bhajan for me.")

1. **User speaks in Kannada:** The elderly user taps to speak naturally in Kannada.
2. **Sarvam processes the speech:** Android sends the audio to the Backend API; Sarvam STT (`saaras:v4`, `kn-IN`) transcribes the utterance.
3. **Sakhie understands the requested action:** The Conversation and Intent layer identifies a media playback intent (`play_bhajan`).
4. **Relevant context is retrieved:** Personal Memory checks if the user has a preferred bhajan or artist.
5. **The system validates the action:** The Orchestrator and Safety Layer confirms YouTube/media intent capability is available on the Android device.
6. **Android opens the supported YouTube content:** The Android app launches the supported YouTube intent/deep link and verifies playback launch.
7. **Sakhie gives spoken confirmation:** Sarvam TTS generates a warm Kannada response confirming the bhajan is playing.

### Journey 2: Placing a Family Call (With Mandatory Confirmation)

> **User:** *"Rahul ko phone lagao."* ("Call Rahul.")

1. **Speech & Intent:** Sarvam STT transcribes the Hindi request; Personal Memory resolves *"Rahul"* to the saved family contact.
2. **Safety Gate:** Because placing a phone call is a **consequential action**, the Orchestrator marks it `requires_confirmation = true` and checks `CALL_PHONE`/dialer permissions.
3. **Spoken Confirmation Prompt:** Sarvam TTS asks in Hindi: *"Kya main Rahul ko call karoon?"* ("Should I call Rahul?").
4. **Execution Only After Confirmation:** Only after the user replies *"Haan"* ("Yes") does the Android app initiate the permissioned call intent; saying *"Nahi"* ("No") cancels cleanly.

For all 11 pipeline steps and specialized flows (reminders, scam detection, health, family tasks), see [PIPELINE.md](PIPELINE.md).

---

## Technology Stack

> **Current Reality:** Only Markdown documentation and Mermaid architecture diagrams exist in the repository today. The stack below represents the **planned** architecture from [ARCHITECTURE.md](ARCHITECTURE.md) and [BUILD_PLAN.md](BUILD_PLAN.md).

| Layer | Current Repo State | Planned Technologies |
| :--- | :--- | :--- |
| **Android Application** | Planned | Kotlin, Android SDK (Intents, Deep Links, Local Alarms, Scoped Accessibility) |
| **AI and Voice** | Planned | Sarvam AI (`saaras:v4` STT, `sarvam-105b-conversations` / `sarvam-105b`, `bulbul:v4-flash` / `bulbul:v3` TTS) |
| **Backend** | Planned | Python (FastAPI) or Node.js REST/WebSocket API |
| **Agent Orchestration** | Planned | Modular single-responsibility agents + central Orchestrator & Safety Layer ([AGENTS.md](AGENTS.md)) |
| **Memory and Database** | Planned | Relational database (users, pairings, schedules, events) + Personal Memory store; Android local cache |
| **Family Dashboard** | Planned | React / Next.js web application |
| **Infrastructure & Deployment** | Planned | Docker, Docker Compose, `.env` configuration, Mock Mode |
| **Testing and Evaluation** | Planned | Unit/integration tests, Mock Mode E2E suite, safety/guardrail evaluation, device testing |

---

## Privacy, Safety, and Trust

- **Transparent AI Identity:** Sakhie always identifies itself as **Sakhie**, an AI assistant—it never impersonates a family member or doctor.
- **Explicit Permissions:** Android permissions are requested progressively with plain-language explanations and explicit consent.
- **Confirmation for Consequential Actions:** Calls, ride-booking launches, and schedule changes require clear spoken confirmation before execution.
- **Protection of Personal & Family Data:** Raw voice audio is not retained indefinitely by default; Family Dashboard access requires QR-based pairing and authorization.
- **Secure API Key Handling:** `SARVAM_API_KEY` is kept strictly on the backend server, never embedded in the Android APK or web frontend.
- **Health Response Boundaries:** Basic health answers use reliable sources and immediately escalate red-flag symptoms.
- **No Independent Medication Changes:** Sakhie never recommends changing, skipping, or doubling prescribed doses.
- **Safe Handling of Suspicious Messages:** Scam indicators (OTPs, fake KYC, malicious links) are explained in simple language without ever auto-opening links or reading/submitting OTPs.

---

## Development and Setup

> **Note:** Stage 1 scaffolding (`docker-compose.yml`, `.env.example`, `android/`, `backend/`, `dashboard/`) has not been committed yet. Only `git clone` is runnable against the current repository.

### Prerequisites (Planned)
- Git
- Docker & Docker Compose
- Python / Node.js (for backend and dashboard development)
- Android Studio & Android SDK (for the Android client)

### Repository Setup (Available Now)
```bash
git clone https://github.com/harshithGowda735/Sakhie.git
cd Sakhie
```

### Environment, Sarvam Credentials & Mock Mode (Planned for Stage 1)
Once Stage 1 configuration lands:
1. Copy `.env.example` to `.env` in the backend/root configuration.
2. Configure Sarvam credentials server-side in `.env`:
   - `SARVAM_API_KEY` — Your Sarvam AI subscription key (sent as `api-subscription-key`).
   - `SAKHIE_MOCK_MODE=true` — Enables deterministic Mock Mode so contributors and judges can run voice, reminder, scam, and dashboard flows locally without API keys.
3. Start services with Docker Compose (`docker compose up --build`) and run the Stage 1–7 test suites as modules are added.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [BUILD_PLAN.md](BUILD_PLAN.md) for full setup and testing conventions.

---

## Project Evaluation and Roadmap

### Evaluation Dimensions
Sakhie is designed to be evaluated across five dimensions:

| Dimension | Focus |
| :--- | :--- |
| **1. Functionality** | Complete end-to-end voice-to-action-to-dashboard workflows with confirmation and offline reminder resilience. |
| **2. Sarvam Depth** | Meaningful multilingual integration across speech recognition, language understanding, and speech generation for Hindi, Kannada, and English. |
| **3. Usefulness** | Directly addressing everyday smartphone accessibility, medication adherence, and scam protection for elderly parents. |
| **4. Originality** | Combining voice-first Android operation, personal memory, safety guardrails, and a connected Family Dashboard in one cohesive system. |
| **5. Polish** | Clear usability for elderly users, deterministic safety reliability, thorough documentation, and reproducible Mock Mode demonstrations. |

### Roadmap

| Stage | Scope | Status |
| :--- | :--- | :--- |
| **Documentation & Specification** | Architecture, pipelines, agent boundaries, Sarvam plan, build plan, contributing guide | **Completed** |
| **Stage 1 — Foundation** | Backend FastAPI skeleton, SQLAlchemy models, Docker Compose, `.env.example`, Mock Mode | **Completed** |
| **Stage 2 — Voice Foundation** | Sarvam STT (`saaras:v4`), Chat (`sarvam-105b-conversations`), TTS (`bulbul:v3`), `/api/v1/voice/audio-turn` | **Implemented (Kannada Live-Verified; Hindi/English `bulbul:v3` TTS Unverified)** |
| **Stage 3 — Conversation Orchestration & Memory** | Persistent sessions, idempotency, bounded context, EN/HI/KN memory extraction & retrieval, consent/soft-delete APIs, Alembic migrations | **Implemented & Tested ([MEMORY.md](MEMORY.md))** |
| **Stage 4 — Android Actions** | YouTube/bhajan playback, family calling, ride-booking assistance, confirmation gates | **Planned** |
| **Stage 4 — Memory & Reminders** | Personal memory, family relationships, medicine schedules, missed-dose follow-ups | **Planned** |
| **Stage 5 — Family Dashboard** | QR pairing, auth, activity timeline, memory graph, Ask interface, task scheduling | **Planned** |
| **Stage 6 — Safety Systems** | Scam detection, health safeguards, symptom escalation, privacy/security tests | **Planned** |
| **Stage 7 — Integration & Evaluation** | E2E tests, physical device testing, latency & safety evaluation, demo prep | **Planned** |

---

## Documentation Index

- [ARCHITECTURE.md](ARCHITECTURE.md) — System components, communication, memory architecture, QR pairing, and security boundaries.
- [PIPELINE.md](PIPELINE.md) — 11-step voice request pipeline and specialized execution/failure flows.
- [BUILD_PLAN.md](BUILD_PLAN.md) — 7-stage implementation roadmap with deliverables and acceptance criteria.
- [AGENTS.md](AGENTS.md) — 8-agent responsibilities, contracts, and central Orchestrator & Safety Layer rules.
- [SARVAM.md](SARVAM.md) — Sarvam AI STT/TTS integration design, configuration, fallbacks, and Mock Mode.
- [MEMORY.md](MEMORY.md) — Stage 3 conversation orchestration, persistent sessions, personal memory, consent/privacy, and Alembic migrations.
- [CONTRIBUTING.md](CONTRIBUTING.md) — Setup, branch/commit conventions, testing expectations, and safety requirements.

---

## Contributing & License

Contributions are welcome—please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. License terms for **Sakhie** will be specified in a `LICENSE` file in this repository.
