# Sakhie — Agent Architecture & Boundaries

> **Status:** Planned agent specification. Currently, the **Sakhie** repository contains documentation only; no agent code is implemented yet.

Sakhie's AI backend is structured as a set of specialized, single-responsibility agents coordinated by a central **Orchestrator and Safety Layer**. Separating interpretation from execution ensures that no individual agent can perform consequential phone actions or bypass safety rules on its own.

---

## 1. Core Orchestration Rule

**Agents may interpret user input and propose actions, but all consequential actions, permission checks, and safety-sensitive responses must pass through the central Orchestrator and Safety Layer before reaching the user or the Android device.**

---

## 2. Agent Definitions

### 2.1 Voice Agent
- **Responsibilities:** Coordinates speech capture metadata, Speech-to-Text (STT) transcription, language detection (`hi-IN`, `kn-IN`, `en-IN`), and Text-to-Speech (TTS) audio synthesis.
- **Inputs:** Audio payload or stream, optional user language preference, and response text from the Orchestrator.
- **Outputs:** Normalized transcript, detected language code, transcription confidence, and synthesized speech audio (or Mock Mode text/audio).
- **Boundaries:** Does not interpret business logic, execute Android actions, or read/write personal memory directly.

### 2.2 Conversation and Intent Agent
- **Responsibilities:** Interprets the user's natural-language transcript, tracks short-term multi-turn dialogue state, resolves ambiguity, and identifies the intended action or conversational reply.
- **Inputs:** Transcript, detected language, short-term session history, and retrieved personal memory context.
- **Outputs:** Structured intent classification, extracted entities (contact name, destination, media query), proposed action descriptor, or a conversational response draft.
- **Boundaries:** Cannot execute Android operations, modify medicine schedules, or override safety guardrails.

### 2.3 Phone Automation Agent
- **Responsibilities:** Translates approved action proposals into Android-compatible action descriptors (intents, deep links, or scoped accessibility workflows) and processes execution feedback from the Android client.
- **Inputs:** Approved action descriptor from the Orchestrator and current device permission/capability manifest.
- **Outputs:** Structured Android execution payload and normalized execution result (launched, failed, missing app, missing permission).
- **Boundaries:** Never executes actions without Orchestrator approval and user confirmation (for consequential actions). Never claims universal control over arbitrary apps.

### 2.4 Memory Agent
- **Responsibilities:** Retrieves relevant personal context (family relationships, routines, preferences) and applies approved updates to long-term personal memory and the memory graph.
- **Inputs:** User ID, query context, or validated memory update requests.
- **Outputs:** Relevant memory snippets for prompt/intent grounding and updated memory records.
- **Boundaries:** Cannot modify prescribed medicine dosages or bypass caregiver/user consent rules.

### 2.5 Health and Reminder Agent
- **Responsibilities:** Manages medicine reminder logic (schedules, missed-dose follow-ups, family escalation flags) and drafts plain-language answers to basic health questions using reliable sources.
- **Inputs:** Medicine schedule state, reminder acknowledgment events, or health-related user queries.
- **Outputs:** Reminder prompts, missed-dose escalation events, or health response drafts annotated with safety metadata.
- **Boundaries:** Strictly forbidden from recommending changing, skipping, or doubling medication. Must flag potentially serious symptoms for escalation.

### 2.6 Scam Detection Agent
- **Responsibilities:** Analyzes suspicious SMS/messages or user-described scenarios for fraud indicators (OTP harvesting, fake KYC notices, urgent payment pressure, suspicious links).
- **Inputs:** Message text or user description of a suspicious interaction.
- **Outputs:** Risk assessment, detected fraud indicators, plain-language warning explanation, and a family-alert trigger when risk is high.
- **Boundaries:** Never auto-interacts with suspicious links or reads/submits OTPs. Advisory and protective only.

### 2.7 Family Dashboard Agent
- **Responsibilities:** Formats interaction summaries for the family activity timeline, updates medicine adherence views, powers the caregiver "Ask" interface over recent activity, and validates incoming caregiver-scheduled tasks.
- **Inputs:** Structured events from the Orchestrator, caregiver queries, and remote task-scheduling requests.
- **Outputs:** Timeline entries, daily summaries, Q&A answers scoped to authorized family data, and validated task payloads for the Android device.
- **Boundaries:** Enforces strict pairing and authorization boundaries; never exposes raw voice audio or data from unpaired devices.

### 2.8 Orchestrator and Safety Layer
- **Responsibilities:**
  - Routes requests across specialized agents according to [PIPELINE.md](PIPELINE.md).
  - Enforces Android permission checks against the device's reported capability state.
  - Enforces deterministic safety rules (scam warnings, medication non-modification, symptom escalation).
  - Manages explicit spoken confirmation gates for consequential actions.
  - Emits structured, privacy-respecting events to the Family Dashboard Agent.
- **Inputs:** Outputs from all specialized agents, device capability state, and user confirmation responses.
- **Outputs:** Final approved spoken response, approved Android action payload (or confirmation prompt), and audit/timeline events.
- **Boundaries:** Central authority for policy enforcement; never delegates safety approval back to downstream agents.

---

## 3. Shared Interfaces & Contracts (Planned)

All agents communicate through typed, internal JSON-serializable contracts mediated by the Orchestrator:
- **Context Envelope:** `session_id`, `user_id`, `language_code`, `device_capabilities`, and `memory_snapshot`.
- **Action Proposal:** `action_type`, `target_app_or_intent`, `parameters`, `requires_confirmation` (boolean), and `missing_permissions`.
- **Safety Verdict:** `allowed` (boolean), `risk_level`, `escalation_required` (boolean), and `policy_reason`.
- **Event Record:** `event_type`, `summary_text`, `timestamp`, `severity`, and `notify_family` (boolean).

---

## 4. Failure Handling & Safety Restrictions

- **Agent Timeout or Error:** If any specialized agent fails or times out, the Orchestrator returns a calm, plain-language fallback response in the user's language and avoids partial or unverified action execution.
- **Low-Confidence Transcription or Intent:** The Orchestrator routes to a brief clarification prompt rather than guessing a consequential action.
- **Deterministic Safety Override:** Even if a conversational draft attempts to suggest a medication change or skip confirmation on a call/ride action, the Orchestrator and Safety Layer blocks it deterministically.
- **Mock Mode Support:** Each external-facing agent (especially Voice and Phone Automation) must support a Mock Mode implementation behind the same internal interface so full orchestration can be tested without API keys or physical devices.
