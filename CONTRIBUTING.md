# Contributing to Sakhie

Thank you for your interest in contributing to **Sakhie**—a voice-first Android companion helping elderly parents use their smartphones independently in Hindi, Kannada, and English.

> **Current Repository State:** Sakhie is currently in its documentation and planning phase (`README.md`, `ARCHITECTURE.md`, `PIPELINE.md`, `BUILD_PLAN.md`, `AGENTS.md`, `SARVAM.md`, and `CONTRIBUTING.md`). Application code, Docker Compose files, and test suites will be added as Stage 1 of [BUILD_PLAN.md](BUILD_PLAN.md) begins.

---

## 1. Project Overview

Sakhie consists of three planned components:
1. **Android Application:** Voice-first mobile client with permissioned Android integrations and offline-friendly medicine reminders.
2. **AI Backend:** Orchestration, multilingual speech processing, personal memory, scam detection, and health safety guardrails.
3. **Family Web Dashboard:** Caregiver interface for activity timelines, medicine status, memory overview, and remote task scheduling.

Before contributing, please read [README.md](README.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [AGENTS.md](AGENTS.md) to understand the project's safety and permission boundaries.

---

## 2. Development Prerequisites (Planned Stack)

Depending on which component you work on, you will need:
- **Git**
- **Docker & Docker Compose** (for running backend, database, and dashboard services locally)
- **Python / Node.js** (for backend and dashboard development once Stage 1 scaffolding is committed)
- **Android Studio & Android SDK** (for Android client development)

---

## 3. Repository & Environment Setup

1. Fork the repository and clone your fork:
   ```bash
   git clone https://github.com/<your-username>/Sakhie.git
   cd Sakhie
   ```
2. Once Stage 1 configuration files are added, copy the environment template:
   ```bash
   cp .env.example .env
   ```
3. Never commit `.env` files, API keys, or device pairing tokens.

---

## 4. Docker Compose & Mock Mode

### Docker Compose (Planned in Stage 1)
Once `docker-compose.yml` is added in Stage 1, local services will be started with:
```bash
docker compose up --build
```

### Mock Mode (Without API Keys)
Sakhie is designed to run locally in **Mock Mode** (`SAKHIE_MOCK_MODE=true`) without requiring live Sarvam AI keys or a physical Android device. Always ensure new backend or dashboard features work cleanly in Mock Mode so contributors and reviewers can test without external credentials.

---

## 5. Branch & Commit Conventions

- **Branches:** Create feature or documentation branches from `main` using descriptive names:
  - `docs/<topic>` (e.g., `docs/architecture-update`)
  - `feat/<feature>` (e.g., `feat/medicine-reminders`)
  - `fix/<issue>` (e.g., `fix/confirmation-timeout`)
- **Commits:** Write clear, concise commit messages in the imperative mood (e.g., `Add medicine reminder schedule model` or `Update scam detection rules`).

---

## 6. Pull Request Guidelines

1. Keep pull requests focused on a single concern or stage deliverable.
2. Clearly describe **what** changed, **why**, and **how** you tested it (including whether tests ran in Mock Mode or against live services).
3. Update relevant documentation (`README.md`, `BUILD_PLAN.md`, etc.) if your change alters architecture, environment variables, or setup steps.
4. Do not mark planned features as completed unless working, tested code is included in the repository.

---

## 7. Testing & Code Quality Expectations

- **Testing:** Add unit and integration tests for new backend logic, safety guardrails, and dashboard flows. Never relax safety assertions to make tests pass.
- **Code Quality:** Keep modules small, single-purpose, and readable. Follow the agent boundaries defined in [AGENTS.md](AGENTS.md)—consequential actions and safety checks must remain centralized in the Orchestrator and Safety Layer.

---

## 8. Security and Privacy Requirements

Because Sakhie serves elderly users and their families, contributors must uphold strict safety and privacy standards:
- **No secrets in code:** Never commit API keys, tokens, or personal data.
- **Explicit confirmation:** Any new consequential phone action must require explicit user confirmation.
- **Scoped Android permissions:** Do not claim or implement unrestricted control over third-party apps; use permissioned Android intents/deep links and explicitly consented integrations.
- **Medical & scam guardrails:** Never weaken medication safety rules (no changing, skipping, or doubling doses) or scam warning logic.

---

## 9. Reporting Bugs and Requesting Features

- Open a GitHub Issue with a clear title, steps to reproduce (for bugs), expected vs. actual behavior, and whether you were running in Mock Mode or on a physical Android device.
- For new features, explain how the proposal fits Sakhie's voice-first, elderly-accessible design and safety boundaries.
