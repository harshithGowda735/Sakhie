# Sakhie — Sarvam AI Integration

> **Status:**
> - **Implemented & Tested (Mocked HTTP):** Backend provider layer (`SarvamHttpClient`, `SarvamSTTProvider`, `SarvamChatProvider`, `SarvamTTSProvider`), audio validation, `ConversationOrchestrator` with personal memory context framing ([MEMORY.md](MEMORY.md)), and `POST /api/v1/voice/audio-turn` pipeline (`45/45` pytest tests passing).
> - **Live API Verified:** End-to-end Kannada (`kn-IN`) round-trip verified via Docker Compose using `saaras:v4`, `sarvam-105b-conversations`, and `bulbul:v3` (`speaker=rupali`, `24000 Hz`). Hindi (`hi-IN`) STT/Chat was previously live-verified with `bulbul:v4-flash`, while Hindi and English TTS defaults on `bulbul:v3` (`ritu`, `priya`) are **not yet live-verified**.
> - **Still Planned:** Streaming STT/TTS evaluation, Android audio capture/playback integration, phone action execution, and caregiver dashboard surfacing.

This document describes **Sakhie**'s integration with **Sarvam AI** (`https://api.sarvam.ai`) for multilingual Speech-to-Text (STT), conversation intelligence, and Text-to-Speech (TTS) across **Hindi (`hi-IN`)**, **Kannada (`kn-IN`)**, and **English (`en-IN`)**.

---

## 1. Provider Architecture

All Sarvam API calls live server-side in `backend/app/providers/` behind a shared async client (`SarvamHttpClient`). Route handlers never call Sarvam directly.

- **`backend/app/providers/sarvam_http.py`:** Shared `httpx.AsyncClient` wrapper managing the `api-subscription-key` header, connect/request timeouts, bounded retries with exponential backoff on transient failures (`429`, `500`, `502`, `503`, `504`, network/timeout errors), and error mapping to `AppError`. Non-retryable client errors (`400`, `401`, `403`, `404`, `422`) are never retried.
- **`backend/app/providers/sarvam_stt.py`:** `SarvamSTTProvider` (`POST /speech-to-text`, `saaras:v4`).
- **`backend/app/providers/sarvam_chat.py`:** `SarvamChatProvider` (`POST /v2/chat/completions`, `sarvam-105b-conversations`).
- **`backend/app/providers/sarvam_tts.py`:** `SarvamTTSProvider` (`POST /text-to-speech`, default `bulbul:v3`).

---

## 2. Integrated APIs & Models

### 2.1 Speech-to-Text (`saaras:v4`)
- **Endpoint:** `POST https://api.sarvam.ai/speech-to-text` (`multipart/form-data`)
- **Auth Header:** `api-subscription-key: <SARVAM_API_KEY>`
- **Model:** `saaras:v4` (configurable via `SARVAM_STT_MODEL`)
- **Mode:** `transcribe` by default (configurable via `SARVAM_STT_MODE`: `transcribe`, `translate`, `verbatim`, `translit`, `codemix`)
- **Languages:** `hi-IN`, `kn-IN`, `en-IN`, or `unknown` (triggers automatic language detection and returns `language_probability`).
- **Audio Constraints:**
  - Supported formats: WAV, MP3, AAC, FLAC, OGG, Opus, M4A, MP4, AIFF, AMR, WMA, WebM.
  - Upload cap: 10 MB (`SARVAM_MAX_AUDIO_BYTES`).
  - Duration limit: 30 seconds REST limit (`SARVAM_MAX_AUDIO_DURATION_SECONDS`). WAV duration is checked directly from the RIFF header before upload; compressed formats rely on Sarvam's server-side enforcement.

### 2.2 Conversation Intelligence (`sarvam-105b-conversations`)
- **Endpoint:** `POST https://api.sarvam.ai/v2/chat/completions`
- **Model:** `sarvam-105b-conversations` (configurable via `SARVAM_CHAT_MODEL`)
- **Format:** OpenAI-compatible `messages` array with `x-session-affinity: <session_id>` header for multi-turn continuity.
- **Behaviour:** System instructions enforce that Sakhie identifies itself as Sakhie (never impersonating family members), speaks concisely and respectfully in the user's language, asks clarifying questions when ambiguous, avoids claiming unexecuted phone actions, and never recommends changing, skipping, or doubling medication.

### 2.3 Text-to-Speech (`bulbul:v3`)
- **Endpoint:** `POST https://api.sarvam.ai/text-to-speech`
- **Model:** `bulbul:v3` (configurable via `SARVAM_TTS_MODEL`)
- **Sample Rate:** `24000` Hz (configurable via `SARVAM_TTS_SAMPLE_RATE`)
- **Speaker IDs:** Always specified explicitly and independently configurable via environment variables (verified against `docs.sarvam.ai` for `bulbul:v3`):
  - `SARVAM_TTS_SPEAKER_KN=rupali` — **Live-verified** with `bulbul:v3` at `24000 Hz`.
  - `SARVAM_TTS_SPEAKER_HI=ritu` — Valid `bulbul:v3` default; **not yet live-verified** with `bulbul:v3`.
  - `SARVAM_TTS_SPEAKER_EN=priya` — Valid `bulbul:v3` default; **not yet live-verified** with `bulbul:v3`.
- **Character Limit:** Enforces the documented 2,500-character REST limit (`SARVAM_MAX_TTS_CHARS`) before calling Sarvam.
- **Audio Response Format:** Returns base64-encoded WAV inside JSON (`audio_base64`, `audio_format: "wav"`).
  - *Trade-off:* Base64-in-JSON keeps the response self-contained with transcript, metadata, and audio in one HTTP round-trip, at the cost of ~33% payload overhead and waiting for full synthesis (no streaming playback yet).

---

## 3. Endpoints

| Endpoint | Purpose | Accepts Client Transcript? |
| :--- | :--- | :--- |
| `POST /api/v1/voice/audio-turn` | Complete audio upload → STT → context → Chat → TTS pipeline (`multipart/form-data`). | **No** |
| `POST /api/v1/voice/turn` | Text-only Stage 1 Mock Mode testing endpoint (returns `501` in live mode). | Yes (mock tests only) |

---

## 4. Environment Configuration

Configured via `.env` (template in [`.env.example`](.env.example)):

```env
SAKHIE_MOCK_MODE=true
SARVAM_API_KEY=
SARVAM_BASE_URL=https://api.sarvam.ai
SARVAM_STT_MODEL=saaras:v4
SARVAM_STT_MODE=transcribe
SARVAM_CHAT_MODEL=sarvam-105b-conversations
SARVAM_TTS_MODEL=bulbul:v3
SARVAM_TTS_SPEAKER_HI=ritu
SARVAM_TTS_SPEAKER_KN=rupali
SARVAM_TTS_SPEAKER_EN=priya
SARVAM_TTS_SAMPLE_RATE=24000
SARVAM_CONNECT_TIMEOUT_SECONDS=5.0
SARVAM_TIMEOUT_SECONDS=15.0
SARVAM_MAX_RETRIES=2
```

**Security:** Real API keys must never be committed or logged. Setting `SAKHIE_MOCK_MODE=false` without `SARVAM_API_KEY` fails configuration validation on startup. Audio bytes, raw transcripts, and API keys are never written to application logs.

---

## 5. Error Handling & Mock Mode

- **Error Handling:** Returns standardized `ErrorResponse` JSON payloads for empty/corrupted audio (`400`), unsupported format (`415`), audio > 30s / empty transcription / unsupported language / TTS > 2,500 chars (`422`), rate limits (`429`), missing key (`503`), timeouts (`504`), and auth/invalid/provider errors (`502`). Never fabricates a successful response when a provider fails.
- **Mock Mode (`SAKHIE_MOCK_MODE=true`):** Runs both endpoints without a Sarvam API key. `POST /api/v1/voice/audio-turn` returns a short valid silent placeholder WAV with `is_mock: true`, `provider: "mock"`, and an explicit disclosure notice.

---

## 6. Testing

Run the full automated test suite (no live API key required):
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
Provider tests (`backend/tests/test_sarvam_providers.py`) and pipeline tests (`backend/tests/test_audio_pipeline.py`) mock HTTP traffic using `httpx.MockTransport`.
