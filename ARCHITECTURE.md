# Sakhie — System Architecture

> **Status:** Backend Stages 1–3, 4A, and 4A.1 (safe dev user provisioning, `PRAGMA foreign_keys=ON` in SQLite, two-sentence pronoun extraction, spoken yes/no confirmation via `awaiting_pending_memory_id`, and Alembic `0004_stage4a1_awaiting_confirm` — see [MEMORY.md](MEMORY.md)) are **implemented and tested** (`60/60` pytest tests passing; live Kannada acceptance scenario verified on PostgreSQL + Sarvam AI). The mother-facing Android application, confirmation-gated calling, and family-side interface remain **planned**.

This document describes the planned modular architecture of **Sakhie**, a voice-first Android companion for elderly users and their families. It uses the same terminology and safety boundaries defined in [README.md](README.md).

---

## 1. Overall System Architecture

Sakhie is organized into three primary components:
1. **Android Application** — The elderly user's voice-first mobile client.
2. **AI Backend** — The orchestration, speech, memory, safety, and event-processing layer.
3. **Family Web Dashboard** — The caregiver interface for monitoring, reminders, memory overview, and remote task scheduling.

```mermaid
flowchart TD
    User["Elderly User (Hindi / Kannada / English)"] <-->|"Voice & Spoken Prompts"| Android["Android Application"]
    Family["Family Member / Caregiver"] <-->|"Web UI"| Dashboard["Family Web Dashboard"]

    subgraph Mobile["Android Application"]
        Audio["Speech Capture & TTS Playback"]
        Ops["Phone Operations (Intents, Deep Links, Scoped Accessibility)"]
        LocalStore["Local Storage & Offline Cache"]
        Perm["Permission & Confirmation Gate"]
    end

    subgraph Backend["AI Backend"]
        API["API & Realtime Gateway"]
        Speech["Speech Processing (STT / TTS)"]
        Orch["Intent & Tool Orchestration"]
        Safety["Scam & Health Safety Guardrails"]
        Mem["Personal Memory & Reminder Engine"]
        Events["Family Event & Notification Processor"]
    end

    subgraph CloudData["Cloud Storage (Planned)"]
        RelDB["Relational Store (Users, Pairings, Schedules, Events)"]
        MemStore["Memory Store (Profiles, Routines, Graph/Context)"]
    end

    Android <-->|"Authenticated HTTPS / Realtime Channel"| API
    Dashboard <-->|"Authenticated HTTPS / Event Stream"| API
    API <--> Speech
    API <--> Orch
    Orch <--> Safety
    Orch <--> Mem
    Orch <--> Events
    Mem <--> MemStore
    Events <--> RelDB
    Mem <--> RelDB
```

---

## 2. Component Responsibilities

### 2.1 Android Application
The Android application is the elderly user's primary interface. It is designed to minimize touch friction and operate reliably under intermittent connectivity.

- **Voice interaction:** Push-to-talk or wake-initiated listening with clear visual listening/speaking states and large, high-contrast fallback controls.
- **Speech capture and playback:** Records user audio with noise-aware capture and plays back synthesized spoken responses clearly at an appropriate pace.
- **Android phone operations:** Executes supported actions such as initiating calls, opening YouTube/bhajan playback, or launching ride-booking flows.
- **Permission management:** Requests runtime Android permissions (microphone, phone/contacts, notifications, and optional accessibility service) with plain-language explanations and explicit user consent.
- **Accessibility-based interaction (where supported):** Uses scoped Android Accessibility Services only when explicitly enabled by the user and only for supported workflows where standard intents or deep links are insufficient. Sakhie does not claim universal control over arbitrary third-party apps.
- **Android intents and deep links:** Prefers standard, reliable Android intents and deep links (e.g., dialer, media, maps/ride apps) before falling back to UI-level assistance.
- **Action confirmation:** Presents clear spoken (and simple visual) confirmation prompts before executing consequential actions such as placing calls, booking rides, or changing schedules.
- **Medicine reminders:** Delivers local alarms and spoken reminders even if network connectivity is temporarily unavailable, and logs user acknowledgments or missed prompts.
- **Local storage and offline-friendly behaviour:** Caches scheduled medicine reminders, essential emergency contacts, and pending interaction events locally so critical reminders still fire offline and sync when connectivity returns.

### 2.2 AI Backend
The AI backend serves as the intelligence, safety, and orchestration layer.

- **Speech processing:** Coordinates multilingual Speech-to-Text (STT) and Text-to-Speech (TTS) for Hindi, Kannada, and English, including code-mixed speech patterns.
- **Intent understanding:** Extracts user intent, entities (e.g., contact names, destinations, medicine names), and urgency from transcribed speech.
- **Tool and action selection:** Maps understood intents to supported, permissioned action descriptors that the Android client can execute or clarify.
- **Conversation management:** Maintains short-term multi-turn dialogue state so follow-ups (e.g., *"Yes, call him"* or *"Play the next one"*) resolve naturally.
- **Personal memory retrieval and updates:** Retrieves relevant family relationships, routines, and preferences to personalize responses, and stores approved updates to long-term memory.
- **Medicine reminder logic:** Manages recurring schedules, tracks acknowledgments, triggers follow-up prompts for missed doses, and escalates missed-dose alerts to family members when configured. Never independently alters medication instructions.
- **Scam detection:** Analyzes suspicious SMS/message text or user-described scenarios for OTP harvesting, fake KYC notices, urgent payment pressure, and suspicious links, returning simple-language warnings.
- **Health response safety:** Answers basic health questions using reliable sources while enforcing strict guardrails—never recommending changing, skipping, or doubling medication, and escalating potentially serious symptoms.
- **Family event and notification processing:** Converts user interactions, reminder statuses, and safety alerts into structured timeline events, daily summaries, and caregiver notifications.

### 2.3 Family Web Dashboard
The Family Web Dashboard gives authorized family members visibility and coordination tools without overwhelming the elderly user.

- **Family activity timeline:** Displays a chronological feed of high-level interactions (e.g., reminders acknowledged, calls initiated, scam warnings triggered).
- **Medicine status:** Tracks upcoming, completed, and missed medicine reminders.
- **Alerts and daily summaries:** Surfaces urgent notifications (such as repeated missed doses, scam alerts, or escalated health concerns) alongside concise daily digests.
- **Personal memory graph:** Presents an inspectable, editable view of stored family members, routines, and preferences so caregivers can verify accuracy or add helpful context.
- **Ask interface:** Allows family members to ask natural-language questions about recent activity (e.g., *"Did Amma take her morning medicine?"*).
- **Task scheduling:** Enables authorized family members to schedule reminders or supported tasks on the elderly user's phone (subject to consent and pairing permissions).
- **Device pairing and management:** Manages linked Android devices, caregiver roles, notification preferences, and pairing revocation.

---

## 3. Component Communication

Communication between the three components is mediated by the AI Backend's API layer so that business logic, safety guardrails, and access control remain centralized.

```mermaid
sequenceDiagram
    participant U as Elderly User
    participant A as Android App
    participant B as AI Backend
    participant D as Family Dashboard

    U->>A: Speaks request
    A->>B: Authenticated voice/text payload + device context
    B->>B: STT, intent, memory lookup, safety checks
    B-->>A: Spoken response + structured action intent (or confirmation prompt)
    A-->>U: Plays spoken response / asks confirmation
    U->>A: Confirms consequential action
    A->>A: Executes permissioned Android intent/deep link
    A->>B: Action result / reminder acknowledgment
    B->>B: Updates memory & timeline events
    B-->>D: Pushes alert or timeline update
```

### Communication Channels (Planned)
- **Android App <-> AI Backend:** Encrypted HTTPS requests for turn-based voice/action orchestration, paired with a low-latency streaming or WebSocket channel where needed for responsive speech interaction and push notifications (FCM or equivalent) for remote task/reminder sync.
- **Family Web Dashboard <-> AI Backend:** Encrypted HTTPS for queries, memory edits, and task scheduling, paired with Server-Sent Events (SSE) or WebSocket updates for live timeline and alert delivery.
- **No direct Device <-> Dashboard connection:** The Family Web Dashboard never connects directly to the elderly user's Android device; all commands and telemetry pass through the AI Backend for authentication, consent validation, and auditability.

---

## 4. API Layer (Conceptual)

> **Note:** Concrete endpoint paths and schemas are not finalized or implemented yet. The API layer is organized into four logical domains:

1. **Device & Session Domain:** Device registration, QR pairing token exchange, session refresh, and capability/permission reporting (telling the backend which Android integrations are currently permitted on the device).
2. **Voice & Conversation Domain:** Audio/transcript submission, multi-turn conversation state, structured action proposals (requiring confirmation vs. informational), and TTS audio/text responses.
3. **Reminders, Memory & Safety Domain:** Medicine schedule sync, reminder acknowledgment/missed-dose reporting, scam-check evaluation, and personal memory CRUD.
4. **Family Dashboard Domain:** Activity timeline retrieval, medicine adherence status, memory graph inspection/updates, natural-language activity Q&A, remote task scheduling, and alert delivery.

---

## 5. Data Flow

The following diagram illustrates how user speech, memory, safety checks, and family visibility flow through the system:

```mermaid
flowchart LR
    In["Voice / Message Input"] --> Pre["STT & Language Detection"]
    Pre --> Ctx["Memory & Context Retrieval"]
    Ctx --> Guard{"Safety & Permission Check"}
    Guard -->|"Scam / High-Risk Health"| Warn["Plain-Language Warning / Escalation"]
    Guard -->|"Consequential Action"| Confirm["Spoken Confirmation Request"]
    Confirm -->|"User Confirms"| Exec["Permissioned Android Execution"]
    Confirm -->|"User Cancels"| Cancel["Cancel & Acknowledge"]
    Guard -->|"Informational / Safe"| Resp["Spoken Response (TTS)"]
    Exec --> Verify["Result Verification"]
    Verify --> Resp
    Resp --> Log["Structured Event & Memory Update"]
    Warn --> Log
    Log --> Dash["Family Timeline & Alerts"]
```

---

## 6. Memory Architecture

Sakhie separates conversational context from durable personal memory:

- **Short-Term Conversation Context:** Ephemeral session state holding recent turns, pending confirmation prompts, and active disambiguation (e.g., *"Which son—Rahul or Vikram?"*). Expires after session inactivity.
- **Long-Term Personal Memory:** Structured facts and relationships—family member names and phone labels, preferred bhajans/artists, frequent ride destinations, and daily routines (e.g., breakfast/walk times).
- **Memory Graph (Family-Inspectable):** Represents entities (people, medicines, places, routines) and their relationships so both the AI Backend and the Family Web Dashboard can reason over and audit stored context.
- **Write Controls:** Routine preferences can be updated from confirmed conversations or by authorized caregivers via the Family Web Dashboard. Medical dosages cannot be modified conversationally by the AI.

---

## 7. Local and Cloud Storage Responsibilities

| Storage Tier | Responsibilities | Rationale |
| :--- | :--- | :--- |
| **Android Local Storage** | Cached medicine schedules, upcoming local alarms, emergency contacts, device pairing credentials (hardware-backed keystore where available), and an offline queue of un-synced acknowledgments/events. | Ensures medicine reminders and basic safety behaviour continue working during poor or absent internet connectivity. |
| **Cloud Storage (AI Backend)** | User & caregiver accounts, pairing records, long-term personal memory, medicine schedules, activity timeline, daily summaries, and alert history. | Enables cross-device continuity, Family Web Dashboard access, and centralized safety/memory orchestration. |

**Data Minimization Principle:** Raw voice audio is processed for transcription and intent understanding and is not retained indefinitely by default; structured event summaries are preferred over storing raw audio recordings.

---

## 8. Authentication and QR-Based Device Pairing

Elderly users should not have to type complex passwords or manage OAuth flows on their own phones. Sakhie uses an assisted, QR-based pairing model:

1. **Family Account Setup:** A family member signs in to the Family Web Dashboard using standard authenticated credentials.
2. **Pairing Code Generation:** The dashboard requests a short-lived, single-use pairing token from the AI Backend and renders it as a QR code (with an optional short numeric fallback code).
3. **Device Linking:** During onboarding on the elderly user's Android phone, the QR code is scanned (by the family member assisting setup or via the app).
4. **Token Exchange:** The Android app exchanges the single-use pairing token for a scoped device credential stored securely on the device.
5. **Consent Review:** Both the elderly user's device and the Family Web Dashboard clearly display what permissions and visibility scopes are active, and either side can revoke pairing at any time.

---

## 9. Permissions and Consent

- **Progressive Permission Requests:** The Android app only requests permissions when needed for a feature the user wants (e.g., microphone for voice, contacts/phone for calling, notifications for reminders).
- **Scoped Accessibility:** If Accessibility Services are used for supported workflows that lack deep links, the scope is strictly documented and requires explicit opt-in during setup.
- **Confirmation Before Consequence:** Even when Android permissions are granted, Sakhie requires spoken confirmation before initiating calls, opening ride bookings with destinations, or altering reminders.
- **Caregiver Transparency:** The elderly user is informed when a family member is paired and what activity summaries or alerts are shared with them.

---

## 10. Error Handling

- **Network Loss / Latency:** If the backend is unreachable, the Android app informs the user in simple language, continues firing locally cached medicine alarms, and queues non-urgent acknowledgments for retry when connectivity returns.
- **Speech Ambiguity or Background Noise:** Instead of guessing, Sakhie asks a short, polite clarifying question in the user's language.
- **Unsupported Android Action or Missing Permission:** If an app is not installed or a permission is denied, Sakhie explains what is missing in plain language and avoids silent failures.
- **Backend / Model Failures:** Graceful fallback responses prevent dead ends; critical safety rules (medication boundaries, scam warnings) are enforced deterministically in orchestration rather than relying solely on unconstrained model output.
- **Mock Mode:** During local development and testing, deterministic mock adapters can simulate speech, Android actions, and notifications without live external dependencies.

---

## 11. Security and Privacy Boundaries

- **Transport Security:** All client-backend communication uses TLS (HTTPS/WSS).
- **Least-Privilege Device Credentials:** Device tokens are scoped strictly to the paired user/device and can be revoked from the Family Web Dashboard.
- **Role-Based Caregiver Access:** Only paired, authorized family members can view activity timelines, receive alerts, or schedule tasks.
- **No Unbounded Device Control:** Sakhie never claims silent or universal control over banking, payment, or arbitrary third-party apps; OTPs and financial credentials are never auto-read or auto-submitted.
- **Deterministic Safety Guardrails:** Health and scam boundaries are enforced at the orchestration/policy layer before responses are returned to the user.
