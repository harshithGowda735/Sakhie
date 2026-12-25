# Sakhie — Sarvam AI Integration Plan

> **Status:** Planned integration. Currently, the **Sakhie** repository contains documentation only; no Sarvam AI client code, API calls, or environment files are implemented yet.

This document describes how **Sakhie** plans to integrate **Sarvam AI** (`https://api.sarvam.ai`) for multilingual Speech-to-Text (STT) and Text-to-Speech (TTS) across **Hindi**, **Kannada**, and **English**, as well as how **Mock Mode** operates when no API key is configured.

---

## 1. Scope of Integration

Sarvam AI is planned for the **Speech Processing** layer inside the AI Backend (see [ARCHITECTURE.md](ARCHITECTURE.md)):
- **Speech-to-Text (STT):** Transcribing elderly users' spoken requests into text.
- **Text-to-Speech (TTS):** Converting Sakhie's responses and confirmation prompts into clear spoken audio.

All Sarvam AI calls are planned to run **server-side in the AI Backend**—never directly from the Android app or Family Web Dashboard—so API keys remain protected and timeouts, retries, and fallbacks are managed centrally.

---

## 2. Speech-to-Text (STT) Integration (Planned)

Based on the official Sarvam AI documentation (`docs.sarvam.ai`):
- **Endpoint (Short Clips up to 30 seconds):** `POST https://api.sarvam.ai/speech-to-text` (`multipart/form-data`).
- **Streaming / Long Audio Options:** Sarvam AI also provides a Realtime Streaming API (for live voice agents) and a Batch API (for longer recordings). Sakhie plans to start with the standard REST endpoint for turn-based voice requests and evaluate streaming for lower latency in later stages.
- **Recommended Model:** `saaras:v4` (with `saaras:v3` available as legacy).
- **Output Modes (`saaras:v4`):** Supports `transcribe` (default), `translate`, `verbatim`, `translit`, and `codemix`. Sakhie plans to use `transcribe` (and evaluate `codemix` for mixed Hindi/Kannada + English utterances).

---

## 3. Text-to-Speech (TTS) Integration (Planned)

Based on the official Sarvam AI documentation (`docs.sarvam.ai`):
- **Standard REST Endpoint:** `POST https://api.sarvam.ai/text-to-speech` (up to 2,500 characters; returns base64-encoded WAV audio).
- **Streaming Endpoint:** `POST https://api.sarvam.ai/text-to-speech/stream` (up to 3,500 characters; streams raw MP3 audio for faster playback).
- **WebSocket Endpoint:** `GET https://api.sarvam.ai/text-to-speech/ws` (for real-time LLM-to-speech streaming).
- **Models (Bulbul family):** `bulbul:v4-flash` (current/recommended) and `bulbul:v3` (previous standard/default).

---

## 4. Supported Languages & Conversation Flow

Sakhie focuses on three primary languages supported by both Sarvam STT (`saaras:v4`) and TTS (`bulbul`):

| Language | BCP-47 Code | Notes |
| :--- | :--- | :--- |
| **Hindi** | `hi-IN` | Primary Indian language support |
| **Kannada** | `kn-IN` | Primary regional language support |
| **English** | `en-IN` | Indian English accent and context |

- **Language Detection:** Sarvam STT supports passing `unknown` as `language_code` when the spoken language is not known in advance, though passing an explicit `language_code` (such as the user's saved preference from Personal Memory) is recommended for higher accuracy.
- **Conversation Flow:**
  1. Android captures the user's voice and sends it to the AI Backend.
  2. Backend sends audio to Sarvam STT (`saaras:v4`), using the user's preferred `language_code` or `unknown` when auto-detecting.
  3. Intent, memory, and safety guardrails run on the transcript.
  4. Backend sends the final response text to Sarvam TTS (`bulbul:v4-flash` / `bulbul:v3`) in the matching language (`hi-IN`, `kn-IN`, or `en-IN`).
  5. Android plays the returned audio to the user.

---

## 5. Backend Integration Boundaries

- **Adapter Pattern:** Sarvam STT and TTS calls will sit behind a clean internal `SpeechProvider` interface in the AI Backend so the Orchestrator and other agents never depend on provider-specific HTTP schemas.
- **No Client-Side Keys:** Neither the Android app nor the Family Web Dashboard will hold or send Sarvam API keys.
- **Audio Retention:** Audio buffers are forwarded in-memory for transcription and not stored permanently by default.

---

## 6. Configuration & API Key Handling (Planned)

Configuration will be supplied via environment variables (documented in `.env.example` during Stage 1):
- `SARVAM_API_KEY` — Subscription key sent in the `api-subscription-key` HTTP header.
- `SARVAM_BASE_URL` — Defaults to `https://api.sarvam.ai`.
- `SARVAM_STT_MODEL` — Defaults to `saaras:v4`.
- `SARVAM_TTS_MODEL` — Defaults to `bulbul:v4-flash` (or `bulbul:v3`).
- `SAKHIE_MOCK_MODE` — Boolean flag (`true`/`false`) to enable Mock Mode without external API calls.

**Security rules:**
- Never commit `.env` files or real API keys to Git.
- Never log `api-subscription-key` headers in application logs or error traces.

---

## 7. Timeout, Retry, and Fallback Behaviour

- **Timeouts:** Enforce strict per-request HTTP timeouts on STT and TTS calls so the elderly user is never left waiting indefinitely on a silent screen.
- **Retries:** Apply bounded retries with short backoff only on transient network errors or `5xx` responses—never retry indefinitely or on `4xx` authentication/validation errors.
- **Fallbacks:**
  - If **STT** fails or times out, Sakhie asks the user politely in simple language to repeat their request (using a locally cached or pre-bundled audio prompt if needed).
  - If **TTS** fails or times out, the backend returns the text response so the Android app can display a large-font message or fall back to Android's built-in on-device TTS where available.

---

## 8. Mock Mode (Without API Keys)

When `SAKHIE_MOCK_MODE=true` or `SARVAM_API_KEY` is unset in local development:
- The `SpeechProvider` interface resolves to a deterministic **Mock Speech Adapter**.
- Predefined sample transcripts or text inputs bypass live Sarvam STT requests.
- TTS returns a lightweight mock audio payload or text-only response marker so the full pipeline, safety checks, reminders, and Family Dashboard can be developed and tested offline with zero external API cost.
