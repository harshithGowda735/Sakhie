# Sakhie — Genuine Son-to-Mother Voice Messaging (Stage 4B)

> **Status:** Implemented and tested (`64/64` pytest tests passing with SQLite `PRAGMA foreign_keys=ON`; Alembic `0001` → `0005` upgrade/downgrade/re-upgrade verified on clean SQLite; `docker compose config -q` validated). Live PostgreSQL migration and container-restart persistence verification remain pending until Docker Desktop is running.

Sakhie never clones the son's voice or fabricates his words. Stage 4B lets an authorized son upload a **genuine audio recording** and lets his mother ask Sakhie naturally in **Kannada**, **Hindi**, or **English** whether he has sent anything, then hear the original preserved recording.

---

## 1. Relationship Ownership & Lifecycle

Every recording is stored in `family_voice_messages` (migration `0005_stage4b_voice_messages`) with foreign keys to `family_relationships`, `users` (`sender_user_id`, `recipient_user_id`), and strict authorization:
- Only the **son** (`rel.caregiver_user_id`) in a valid `FamilyRelationship` can upload a recording.
- Only the intended **mother** (`recipient_user_id`) can stream `/audio` or acknowledge `/played`.
- Unauthorized or cross-family reads return `404` to avoid message ID enumeration leakage.

**Lifecycle:** `sent` → `delivered` → `played`
- `POST /api/v1/family/messages`: creates message in `sent` state.
- `GET /api/v1/family/messages/{id}` or `/audio` (by recipient): transitions `sent` → `delivered`, **never** marks `played`.
- `POST /api/v1/family/messages/{id}/played` (by recipient): explicitly marks `played` (idempotent).

---

## 2. Audio Storage & Validation

- **Storage abstraction (`backend/app/services/audio_storage.py`):** `AudioStorage` protocol with `LocalAudioStorage` implementation. Stores only opaque generated keys (`<uuid4>.<ext>`) in PostgreSQL—never base64 audio or raw filesystem paths.
- **Docker volume:** `docker-compose.yml` mounts `sakhie_audio:/var/lib/sakhie/family_audio` (`VOICE_MESSAGE_STORAGE_DIR`). Local Docker storage is for **development only**; production should swap in an object-storage implementation behind `AudioStorage`.
- **Content validation (`family_message_service.py`):** Validates non-empty size (≤ 10 MB), **actual magic bytes** (WAV, MP3, OGG, FLAC, M4A, WebM), and WAV duration (≤ 120s). Writes atomically via temporary files and enforces path-traversal protection.

---

## 3. API Endpoints (Temporary `X-User-Id` Dev Identity)

| Method | Path | Authorized Caller | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/family/messages` | Son (`caregiver_user_id`) | Upload genuine recording (`audio`, `relationship_id`, optional `idempotency_key`) |
| `GET` | `/api/v1/family/messages?unread_only=false&limit=20&offset=0` | Mother (`recipient_user_id`) | List received messages (newest-first + `unread_count`) |
| `GET` | `/api/v1/family/messages/{message_id}` | Mother or Son | Read metadata (never exposes storage paths) |
| `GET` | `/api/v1/family/messages/{message_id}/audio` | Mother only | Stream original preserved audio (`Cache-Control: no-store`, never marks `played`) |
| `POST` | `/api/v1/family/messages/{message_id}/played` | Mother only | Explicitly acknowledge completed playback (idempotent) |

> **Security Note:** `X-User-Id` is a temporary development-only identity boundary, **not** production authentication. Secure accounts and QR-based family pairing remain planned.

---

## 4. Conversation Integration (Backend Truth)

`ConversationOrchestrator` checks `family_message_intent.py` **before** calling Sarvam Chat:
- **Kannada:** `ನನ್ನ ಮಗ ಏನಾದರೂ ಸಂದೇಶ ಕಳುಹಿಸಿದ್ದಾನಾ?`, `ಅರವಿಂದ್ ನನಗೆ ಏನಾದರೂ ಹೇಳಿದ್ದಾನಾ?`, `ನನ್ನ ಮಗನ ಧ್ವನಿ ಸಂದೇಶ ಕೇಳಿಸು.`
- **Hindi:** `क्या मेरे बेटे ने कोई संदेश भेजा है?`, `मेरे बेटे का वॉइस मैसेज सुनाओ।`
- **English:** `Has my son sent me a message?`, `Play my son's voice message.`

Sakhie's TTS announcement is strictly separated from the son's original recording via `VoiceAudioTurnResponse.family_message` (`available`, `unread_count`, `message_id`, `sender_name`, `audio_endpoint`, `duration_seconds`, `status`). When no unread messages exist, Sakhie responds honestly without inventing messages.
