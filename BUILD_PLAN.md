# Sakhie — Build Plan

> **Current Repository Evidence:** Only project documentation (`README.md`, `ARCHITECTURE.md`, `PIPELINE.md`, `BUILD_PLAN.md`, `AGENTS.md`, `SARVAM.md`, and `CONTRIBUTING.md`) exists in the repository. No application source code, Docker configuration, database schema, or tests have been implemented yet.

This document outlines a practical, staged implementation roadmap for **Sakhie**. Status labels reflect actual repository evidence:
- **Completed:** Verified in the repository today.
- **In Progress:** Actively started in code (none currently).
- **Planned:** Not yet implemented.

---

## Stage 1 — Foundation (`Planned`)

### Objectives
Establish the monorepo layout, local development environment, core service skeletons, and deterministic Mock Mode so all subsequent work can run locally without external API keys.

### Deliverables
- Repository directory structure (`android/`, `backend/`, `dashboard/`, `docs/`).
- Backend API foundation with health check and configuration loading.
- Android application foundation with basic UI shell and permission scaffolding.
- Family web dashboard foundation with layout and routing shell.
- Relational database setup and initial schema migrations.
- `docker-compose.yml` for local backend, database, and dashboard services.
- `.env.example` environment configuration template.
- Deterministic **Mock Mode** for running flows without external API keys.

### Dependencies
- Agreed architecture and pipeline specs ([ARCHITECTURE.md](ARCHITECTURE.md), [PIPELINE.md](PIPELINE.md)).

### Acceptance Criteria
- `docker compose up` starts backend, database, and dashboard cleanly in Mock Mode.
- Android project builds cleanly on a standard local SDK setup.
- Backend health endpoint responds and reports active Mock Mode status.
- No secrets or API keys are required to run local smoke checks.

---

## Stage 2 — Voice Foundation (`Planned`)

### Objectives
Enable end-to-end spoken interaction in Hindi (`hi-IN`), Kannada (`kn-IN`), and English (`en-IN`).

### Deliverables
- Android speech capture (push-to-talk / voice trigger) and audio playback.
- Backend Speech-to-Text (STT) adapter (Sarvam AI + Mock Mode adapter).
- Language detection and handling for Hindi, Kannada, and English (including code-mixed utterances).
- Intent understanding and multi-turn conversation state management.
- Backend Text-to-Speech (TTS) adapter (Sarvam AI + Mock Mode adapter).

### Dependencies
- Stage 1 (Backend, Android, and Mock Mode foundations).

### Acceptance Criteria
- Spoken or mocked audio in Hindi, Kannada, and English produces structured intent output.
- Sakhie returns a spoken (or mocked TTS) response in the user's detected/preferred language.
- Timeouts and provider errors fall back gracefully without crashing the client.

---

## Stage 3 — Android Actions (`Planned`)

### Objectives
Allow the Android app to execute supported phone operations safely through permissioned Android integrations and explicit confirmation.

### Deliverables
- Phone action orchestration contract between backend and Android client.
- YouTube / bhajan playback via Android intents/deep links.
- Family calling via permissioned dialer/call intents.
- Ride-booking assistance with destination pre-fill via supported deep links.
- Progressive Android permission handling and capability reporting.
- Spoken confirmation gate before any consequential action executes.

### Dependencies
- Stage 2 (Voice Foundation).

### Acceptance Criteria
- Consequential actions (calls, ride booking) always prompt for spoken confirmation before execution.
- Declining a confirmation cancels the action cleanly.
- Missing permissions or missing target apps produce clear, spoken explanations in the user's language.

---

## Stage 4 — Personal Memory and Reminders (`Planned`)

### Objectives
Give Sakhie persistent personal context and reliable, offline-friendly medicine reminders.

### Deliverables
- Personal memory store for family relationships, routines, and user preferences.
- Memory retrieval and safe update workflows integrated into conversation orchestration.
- Medicine schedule creation and local Android alarm/notification scheduling.
- Missed-reminder follow-up prompts and escalation triggers.

### Dependencies
- Stage 1 (Database) and Stage 2 (Voice Foundation).

### Acceptance Criteria
- References such as family roles or favorite bhajans resolve using stored personal memory.
- Medicine reminders fire locally on Android even when offline.
- Missed reminders trigger a follow-up prompt and record a missed-dose event for family notification.
- Conversational flows never alter medication dosage or instructions.

---

## Stage 5 — Family Dashboard (`Planned`)

### Objectives
Provide authorized family members with visibility, memory oversight, and remote task scheduling.

### Deliverables
- Family authentication flow.
- QR-based device pairing and pairing revocation.
- Family activity timeline and medicine adherence status view.
- Inspectable/editable personal memory graph.
- Natural-language "Ask" interface over family activity.
- Remote task and reminder scheduling to the paired Android device.
- Alerts and daily summary notifications.

### Dependencies
- Stage 1 (Dashboard & DB), Stage 3 (Android Actions), Stage 4 (Memory & Reminders).

### Acceptance Criteria
- A family member can pair an Android device via a single-use QR token.
- Dashboard displays synced activity events and medicine statuses from the paired device.
- Tasks scheduled on the dashboard appear and trigger on the elderly user's Android app.
- Unpaired or revoked devices cannot access or submit user data.

---

## Stage 6 — Safety Systems (`Planned`)

### Objectives
Enforce deterministic guardrails for scam protection, health guidance, emergency escalation, and privacy.

### Deliverables
- Scam detection pipeline for suspicious messages (OTP requests, fake KYC, malicious links).
- Plain-language scam risk explanations and family alert triggers.
- Health response safeguards (reliable sourcing, strict no-dosage-change rule).
- Emergency symptom escalation workflow with one-step family call offer.
- Privacy, permission-boundary, and authorization test suite.

### Dependencies
- Stage 2 (Voice), Stage 4 (Reminders), Stage 5 (Family Alerts).

### Acceptance Criteria
- Test cases for OTP/KYC scams produce clear warnings and dashboard alerts.
- Queries asking to skip, double, or change medication are consistently refused with doctor/family referral.
- High-risk symptom inputs trigger immediate escalation guidance.
- Caregiver endpoints enforce strict pairing/authorization checks.

---

## Stage 7 — Integration and Evaluation (`Planned`)

### Objectives
Validate the complete system end-to-end on real Android hardware and prepare a reliable demonstration.

### Deliverables
- End-to-end integration tests across Android, AI Backend, and Family Dashboard.
- Physical Android device testing across Hindi, Kannada, and English flows.
- Voice round-trip latency measurement and optimization.
- Offline/reconnect reliability testing.
- Safety evaluation across adversarial scam and health prompts.
- Hackathon demo script and reproducible Mock Mode walkthrough.

### Dependencies
- Stages 1 through 6.

### Acceptance Criteria
- Full voice-to-action-to-dashboard flows pass end-to-end in both Mock Mode and live mode.
- Safety evaluation suite passes with zero guardrail bypasses.
- Demo flow runs reproducibly from clean setup instructions.
