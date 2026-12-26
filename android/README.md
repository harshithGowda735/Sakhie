# Sakhie — Mother's Android Application (Stage 5A)

A simple, warm, voice-first **Kotlin + Jetpack Compose** Android application designed for an elderly mother to talk naturally in **Kannada**, **Hindi**, or **English** and listen to genuine voice messages shared by her son.

## Screens
1. **Home / Talk:** One large circular microphone button with clear states (`Ready` / `Listening` / `Thinking` / `Speaking`), stop-playback control, and a prominent banner when the son has sent an unread voice message.
2. **Son's Voice Messages:** Large, high-contrast cards badged **New** / **Played**, single big tap to Play / Stop / Replay original recordings. Explicit playback acknowledgement (`POST /api/v1/family/messages/{id}/played`) is sent **only** after playback finishes.
3. **Language Settings:** Three large cards for **ಕನ್ನಡ (Kannada)**, **हिन्दी (Hindi)**, and **English**.

## Backend Integration
Communicates directly with the existing Sakhie FastAPI backend (no mock APIs):
- `POST /api/v1/voice/audio-turn` (`multipart/form-data`, `audio` 16 kHz PCM WAV)
- `GET /api/v1/family/messages`
- `GET /api/v1/family/messages/{id}/audio`
- `POST /api/v1/family/messages/{id}/played`
- `GET /health`

API base URL and temporary development `X-User-Id` are configured via Gradle properties or environment variables (`SAKHIE_API_BASE_URL`, `SAKHIE_DEV_USER_ID`). Default emulator URL is `http://10.0.2.2:8000`.

> **Note:** QR-based pairing, production authentication, and the son's website are planned for later stages.

## Build & Test
```powershell
cd android
gradle testDebugUnitTest assembleDebug "-Pkotlin.compiler.execution.strategy=in-process"
```
Generated debug APK:
`android/app/build/outputs/apk/debug/app-debug.apk`

Install on a connected Android phone:
```powershell
adb install -r android\app\build\outputs\apk\debug\app-debug.apk
```
To point a physical phone at your laptop's backend on the same Wi-Fi, pass `-PSAKHIE_API_BASE_URL=http://<YOUR_PC_LAN_IP>:8000`.
