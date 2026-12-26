# Sakhie — Request & Execution Pipelines

> **Status:** Backend voice-turn pipeline (`POST /api/v1/voice/audio-turn`: audio validation → Sarvam STT → `ConversationOrchestrator` [session resolution, idempotency, spoken yes/no confirmation resolver, genuine family voice message check, bounded history, confirmed relationship memory retrieval, Sarvam Chat, safe extraction + pending confirmation queue, atomic persistence] → Sarvam TTS → base64 WAV response + optional `family_message` reference) is **implemented and tested** (`64/64` pytest tests passing; see [MEMORY.md](MEMORY.md) and [VOICE_MESSAGING.md](VOICE_MESSAGING.md)). Phone-call execution and client UIs remain **planned**.

This document traces how voice requests, reminders, safety checks, and family-scheduled tasks move through **Sakhie**. It aligns with the components and boundaries defined in [ARCHITECTURE.md](ARCHITECTURE.md) and [README.md](README.md).

---

## 1. End-to-End Voice Request Pipeline

Every spoken interaction follows an 11-step pipeline designed for clarity, safety, and recoverability:

1. **Elderly user speaks naturally:** The user speaks in Hindi, Kannada, or English (including natural code-mixing).
2. **Android captures the voice:** The Android app records the audio stream and applies basic silence/noise detection.
3. **Speech-to-text processes the audio:** The audio is transcribed into text along with language/confidence metadata.
4. **Language and intent are identified:** The AI backend determines the user's language, primary intent, and key entities (e.g., contact name, destination, medicine name).
5. **Relevant memory and context are retrieved:** Short-term conversation history and long-term personal memory (family relations, routines, preferences) are fetched to resolve references like *"call my daughter"* or *"play my morning bhajan"*.
6. **The orchestration layer determines the appropriate action:** The backend selects whether to answer conversationally, propose a phone action, trigger a safety warning, or ask a clarifying question.
7. **Safety and permission checks are performed:**
   - Health and scam guardrails inspect the request and draft response.
   - Device capability/permission state is checked to confirm the Android app can perform any proposed action.
   - Consequential actions are marked as requiring explicit spoken user confirmation.
8. **The required tool or Android operation is executed:** Once safe and confirmed, the Android app executes the supported operation via permissioned Android intents, deep links, or scoped accessibility workflows.
9. **The result is verified where possible:** The Android app checks the outcome (e.g., intent launched, media playback started, call screen opened, or error returned) and reports status back.
10. **Sakhie responds through speech:** The backend generates a calm, simple-language response in the user's language, and the Android app plays it aloud via TTS.
11. **Relevant events are stored for the family dashboard:** A structured, privacy-respecting event summary (without raw audio) is recorded for the Family Web Dashboard timeline and alert processor.

```mermaid
flowchart TD
    S1["1. User Speaks Naturally"] --> S2["2. Android Captures Voice"]
    S2 --> S3["3. Speech-to-Text (STT)"]
    S3 --> S4["4. Language & Intent Identification"]
    S4 --> S5["5. Memory & Context Retrieval"]
    S5 --> S6["6. Orchestration Selects Action"]
    S6 --> S7{"7. Safety & Permission Checks"}
    S7 -->|"Needs Confirmation"| Confirm["Ask Spoken Confirmation"]
    Confirm -->|"Confirmed"| S8["8. Execute Tool / Android Operation"]
    Confirm -->|"Declined"| S10["10. Respond via Speech (Cancelled)"]
    S7 -->|"Safe & Informational"| S10
    S8 --> S9["9. Verify Result (Where Possible)"]
    S9 --> S10
    S10 --> S11["11. Store Event for Family Dashboard"]
```

---

## 2. Specialized Pipelines

### 2.1 Conversation Pipeline
Used for everyday companionship, general queries, and memory-assisted dialogue.

1. User speech is transcribed and matched to the active conversation session.
2. Personal memory provides helpful context (e.g., preferred language, family names, daily routines).
3. The orchestration layer generates a warm, concise response free of technical jargon.
4. Any new user-approved preferences (e.g., *"I like listening to Hanuman Chalisa in the evening"*) are queued for memory update.
5. Response is spoken aloud via TTS and a high-level interaction entry is logged if relevant.

---

### 2.2 Phone Action Pipeline
Used for supported Android operations: playing bhajans/YouTube content, initiating calls to family members, and assisting with ride booking and destination setup.

```mermaid
sequenceDiagram
    participant U as Elderly User
    participant A as Android App
    participant B as AI Backend

    U->>A: "Call Rahul" / "Book a cab to Apollo Hospital"
    A->>B: Voice / Transcript + Device Permission State
    B->>B: Resolve "Rahul" or destination from Personal Memory
    B->>B: Check Android permissions & mark action as consequential
    B-->>A: Spoken confirmation prompt ("Call Rahul now?")
    A-->>U: Plays confirmation prompt
    U->>A: "Yes"
    A->>B: User confirmed
    B-->>A: Structured Android action descriptor (Intent / Deep Link)
    A->>A: Execute permissioned Intent / Deep Link
    A->>B: Execution status (launched / failed)
    B-->>A: Spoken confirmation or recovery guidance
```

- **Permissioned scope:** Only supported actions with granted Android permissions are executed. Sakhie does not claim universal control over arbitrary apps.
- **Verification:** The Android client verifies that the target intent or deep link resolved cleanly (for example, confirming a target app is installed) and reports failures back to the backend.

---

### 2.3 Medicine Reminder Pipeline
Designed for reliability—including offline resilience—and strict medication safety.

```mermaid
flowchart TD
    Sched["Schedule Created (Setup / Family Dashboard)"] --> Sync["Synced to Android Local Storage"]
    Sync --> Trigger["Local Alarm Fires at Scheduled Time"]
    Trigger --> Speak["Sakhie Speaks Reminder + Shows Simple Prompt"]
    Speak --> Ack{"User Response?"}
    Ack -->|"Taken / Acknowledged"| Done["Log Taken & Sync to Family Dashboard"]
    Ack -->|"No Response"| Retry["Ask Again After Follow-up Interval"]
    Retry --> Ack2{"Response on Follow-up?"}
    Ack2 -->|"Taken"| Done
    Ack2 -->|"Still Missed"| Alert["Notify Designated Family Members"]
```

- **Offline-friendly:** Scheduled reminders are cached locally on Android so alarms and spoken prompts still fire without internet access.
- **Safety rule:** Sakhie never independently changes dosage, timing, or instructions.

---

### 2.4 Scam Detection Pipeline
Protects elderly users from common digital fraud patterns such as OTP requests, fake KYC updates, and suspicious links.

1. **Trigger:** Either the user reads/shares a suspicious message aloud, asks about a call/SMS, or submits a message through a permitted notification/message-check flow.
2. **Analysis:** The AI backend evaluates the content for fraud signals (urgency tactics, OTP/PIN requests, fake bank/KYC claims, untrusted URLs, impersonation).
3. **Plain-Language Explanation:** Instead of showing technical security warnings, Sakhie explains *why* it looks risky in simple Hindi, Kannada, or English (e.g., *"Banks never ask for your OTP over a message or call. Please do not share this code."*).
4. **Action Guidance:** Advises the user not to click links or share OTPs, and offers to call a trusted family member if needed.
5. **Family Alert:** Logs a scam-warning event so designated family members are alerted on the Family Dashboard.

---

### 2.5 Health Question Pipeline
Provides accessible health information with strict medical safety boundaries.

1. **Input & Intent:** User asks a health-related question (e.g., about a symptom, diet, or general wellness).
2. **Boundary Check:**
   - **Medication rule:** If the user asks about changing, skipping, or doubling a dose, Sakhie refuses to recommend any change and advises contacting their doctor or family member.
   - **Symptom escalation:** If the query mentions potentially serious symptoms (e.g., chest pain, severe breathing difficulty, sudden dizziness, fainting), Sakhie immediately prioritizes calm escalation—advising urgent medical help and offering to call a designated family member.
3. **Reliable Response:** For safe, general questions, Sakhie answers in simple, understandable language grounded in reliable health sources.
4. **Dashboard Visibility:** Escalations and health-concern events are surfaced to family members.

---

### 2.6 Family Task Execution Pipeline
Allows authorized family members to schedule reminders or supported tasks from the Family Web Dashboard.

1. **Schedule Creation:** A paired family member creates a task or reminder on the Family Web Dashboard (e.g., *"Remind Papa to carry his umbrella at 4 PM"* or *"Schedule evening medicine reminder"*).
2. **Validation & Storage:** The AI backend validates caregiver authorization, pairing status, and task type, then stores the schedule.
3. **Device Delivery:** The backend pushes the task update to the paired Android device (and queues it if the device is offline).
4. **Local Scheduling & Execution:** The Android app caches the task locally and triggers the spoken reminder or supported prompt at the scheduled time.
5. **Status Feedback:** Completion, dismissal, or missed status is synced back to the Family Web Dashboard timeline.

---

## 3. Failure Handling and Confirmation Flow

### Confirmation Flow
Consequential actions always pass through a confirmation gate before execution:
1. **Summarize clearly:** Sakhie states the exact action in simple language (e.g., *"Should I call Dr. Sharma?"* or *"Should I open Uber with destination City Hospital?"*).
2. **Wait for explicit affirmative:** Proceeds only on clear confirmation; ambiguous replies trigger one polite re-prompt.
3. **Easy cancellation:** Any *"no"*, *"wait"*, or *"cancel"* immediately aborts the action without side effects.

### Failure Handling
- **Unclear Speech / Noise:** Ask the user to repeat slowly; never guess a consequential action from low-confidence transcription.
- **Missing App or Denied Permission:** Inform the user simply (e.g., *"I don't have permission to place calls yet"*) and log a setup-needed note for the family dashboard if appropriate.
- **Network Unavailable:** Inform the user calmly, keep local medicine reminders running, and queue pending status events for sync when connectivity returns.
- **Action Execution Failure:** If an Android intent or deep link fails to launch, Sakhie reports the failure plainly rather than pretending the action succeeded.
