# Sakhie

> *"Beta, yeh phone mujhse nahi chalta."*

**Sakhie** is a voice-first Android companion designed to help elderly parents independently operate their smartphones through natural conversations in their own language—without needing to navigate complicated touch interfaces.

> **Status:** Early repository initialization. This `README.md` defines the project vision, architecture, safety principles, and planned roadmap. Application code has not yet been implemented.

---

## Problem Statement

For many elderly parents, modern smartphones feel intimidating rather than empowering:
- **Complex touch interfaces:** Small tap targets, nested menus, and shifting app layouts create constant friction.
- **Language barriers:** Most interfaces and error prompts assume fluency in English or technical jargon.
- **Dependence on family:** Everyday tasks—calling relatives, playing devotional music, booking a ride, or checking messages—often require waiting for help from children or caregivers.
- **Digital safety risks:** Elderly users are frequently targeted by OTP scams, fake KYC messages, and malicious links they may not recognize.
- **Medication & health management:** Missed doses and confusing health information create anxiety for both parents and their families.

## Our Solution

Sakhie replaces complex screen navigation with a patient, conversational voice companion in Hindi, Kannada, and English. Instead of forcing elderly users to learn app workflows, Sakhie listens to natural speech, understands intent in context, confirms consequential actions, and executes supported tasks through permissioned Android integrations—while keeping designated family members informed through a dedicated Family Dashboard.

---

## Key Features

> All capabilities below describe the **planned** feature set for Sakhie.

### 1. Voice-First Interaction
- Natural, back-and-forth conversations in **Hindi**, **Kannada**, and **English**.
- Speech input and clear, natural spoken responses.
- Designed specifically for elderly users who struggle with touch-based navigation.

### 2. Permissioned Phone Operation
- Play bhajans and YouTube content.
- Initiate phone calls to family members.
- Assist with booking rides and setting destinations.
- Execute supported phone actions through **permissioned Android integrations** (Sakhie does not claim universal control over every Android application).
- Always ask for explicit user confirmation before performing consequential actions.

### 3. Personal Memory
- Remember family members, daily routines, and personal preferences.
- Maintain helpful context across conversations.
- Deliver relevant reminders grounded in stored personal context.

### 4. Medicine Reminders
- Schedule and deliver timely voice reminders.
- Follow up gently when a reminder is missed.
- Notify designated family members when appropriate.
- **Strict safety boundary:** Never independently change, skip, or modify medication instructions.

### 5. Scam Protection
- Inspect suspicious messages for potential fraud patterns.
- Warn users about OTP requests, fake KYC messages, and suspicious links.
- Explain risks in simple, calm, everyday language.

### 6. Health Assistance
- Answer basic health-related questions in clear, understandable language using reliable sources.
- **Strict safety boundary:** Never recommend changing, skipping, or doubling medication.
- Escalate potentially serious symptoms and advise seeking timely medical or family attention.

### 7. Family Dashboard
- View a daily activity timeline and medicine reminder status.
- Review family interaction history and an overview of stored personal memory.
- Ask questions about relevant recent activity.
- Schedule tasks or reminders on the elderly user's phone.
- Receive important alerts and summaries.

---

## How Sakhie Works

1. **Voice Input:** The user speaks naturally in Hindi, Kannada, or English.
2. **Speech & Intent Understanding:** Speech is transcribed and interpreted alongside the user's personal memory and active context.
3. **Safety & Confirmation Check:**
   - Potentially risky messages or requests are evaluated by the scam/safety layer.
   - Consequential actions (such as placing a call, booking a ride, or modifying schedules) trigger a clear spoken confirmation prompt before execution.
4. **Action Execution & Spoken Response:** Supported actions run via permissioned Android APIs/intents, and Sakhie responds aloud in the user's language.
5. **Family Sync:** Relevant summaries, missed-reminder alerts, and timeline updates are surfaced to authorized caregivers on the Family Dashboard.

---

## System Overview

```mermaid
flowchart LR
    User["Elderly User (Voice)"] <--> Android["Android Client (Permissioned Integrations)"]
    Android <--> Core["Sakhie Core Orchestrator"]
    Core <--> Speech["Multilingual Speech (STT / TTS)"]
    Core <--> AI["Intent, Safety & Health Guardrails"]
    Core <--> Memory["Personal Memory & Reminders Store"]
    Core <--> Dashboard["Family Dashboard (Web)"]
    Dashboard <--> Family["Family Members / Caregivers"]
```

---

## Technology Stack

> **Planned stack** (subject to refinement as implementation progresses):

| Layer | Planned Technologies |
| :--- | :--- |
| **Android Client** | Kotlin, Android SDK (permissioned Intents, Notification/Accessibility integrations where explicitly authorized) |
| **Backend & Orchestration** | Python (FastAPI) or Node.js |
| **Speech & Language** | Multilingual STT/TTS and LLM orchestration for Hindi, Kannada, and English |
| **Data & Memory** | Relational / document storage for reminders, activity timeline, and personal memory |
| **Family Dashboard** | React / Next.js web application |

---

## Supported Languages

Sakhie is designed for natural voice input and spoken responses in:
- **Hindi**
- **Kannada**
- **English**

---

## Privacy, Consent, and Safety Principles

Sakhie is built around strict guardrails for elderly safety and dignity:
- **Explicit Confirmation:** Sensitive or consequential actions (placing calls, ride bookings, scheduling changes) require clear user confirmation before execution.
- **Scoped Android Control:** Sakhie operates strictly through permissioned Android integrations for supported workflows—it does not claim or attempt unrestricted control over arbitrary third-party apps.
- **Medication & Medical Boundaries:** Sakhie never recommends changing, skipping, or doubling prescribed medication and escalates potentially serious symptoms rather than diagnosing.
- **Scam Awareness:** Potential fraud indicators (OTP requests, fake KYC notices, suspicious links) are flagged and explained in plain language.
- **Consent-First Family Visibility:** Family Dashboard access and alerts are governed by explicit consent and scoped to relevant caregiving information.

---

## Project Structure

### Current Repository
```text
Sakhie/
└── README.md
```

### Planned Repository Layout
```text
Sakhie/
├── android/          # Android voice-first client and permissioned integrations
├── backend/          # Orchestration API, memory, reminders, and safety guardrails
├── dashboard/        # Family Dashboard web interface
├── docs/             # Architecture notes and design specifications
├── CONTRIBUTING.md   # Contribution guidelines (planned)
└── README.md
```

---

## Local Setup Overview

Application source code has not yet been added to this repository. Once modules are implemented, local setup will follow standard steps:

```bash
git clone https://github.com/harshithGowda735/Sakhie.git
cd Sakhie
```

Component-specific environment variables, Android build steps, and backend/dashboard run commands will be documented here as each module lands.

---

## Mock Mode

A **Mock Mode** is planned to support local development, testing, and hackathon demonstrations without requiring a physical Android device or live external telephony/ride-hailing APIs:
- Simulate voice prompts and spoken responses across Hindi, Kannada, and English.
- Exercise confirmation flows for calls, media playback, and ride-booking intents.
- Test medicine reminder scheduling, missed-dose follow-ups, and scam-message warnings.
- Preview Family Dashboard timelines, alerts, and task scheduling against deterministic mock data.

---

## Current Development Status

| Area | Status |
| :--- | :--- |
| Repository & Project Specification (`README.md`) | Completed |
| Voice-First Multilingual Pipeline | Planned |
| Permissioned Android Integrations | Planned |
| Personal Memory & Medicine Reminders | Planned |
| Scam Protection & Health Guardrails | Planned |
| Family Dashboard & Mock Mode | Planned |

---

## Roadmap

- **Phase 1 — Foundation & Mock Mode:** Repository scaffolding, backend API skeleton, multilingual voice pipeline prototype, and deterministic Mock Mode.
- **Phase 2 — Core Android Companion:** Voice-first Android client with confirmation-gated integrations for calls, bhajans/YouTube playback, and ride-booking assistance.
- **Phase 3 — Memory, Reminders & Safety:** Persistent personal memory, medicine reminder scheduling with missed-dose follow-ups, scam message detection, and health escalation guardrails.
- **Phase 4 — Family Dashboard:** Caregiver timeline, reminder status, memory overview, Q&A over activity, remote task scheduling, and alert notifications.

---

## Contributing

Contributions are welcome. Please see [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines once the repository's code structure and issue templates are finalized.

---

## License

License terms for **Sakhie** will be specified in a `LICENSE` file in this repository.
