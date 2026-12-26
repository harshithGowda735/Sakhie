# Sakhie — Son's Web Application (Stage 6)

A warm, responsive **React + TypeScript + Vite** web application for a son living away from home to record his genuine voice and share it with his mother on her Sakhie Android phone.

## Features
- **Home Dashboard:** Real backend connection status, linked mother relationship summary, live sent/unplayed/played counts, and quick actions.
- **Record a Voice Message:** Browser microphone capture encoded directly to **16-bit mono PCM WAV** (compatible with Sakhie's magic-byte validator and Android `MediaPlayer`), preview playback, discard & re-record, and idempotent upload to `POST /api/v1/family/messages`.
- **Sent Voice Messages:** Paginated history with real `Uploaded` / `Available / Retrieved` / `Played` status and inline audio replay.
- **Communication Settings:** Server-backed personal memory consent toggle (`GET`/`PATCH /api/v1/memories/preferences`) and temporary development `X-User-Id` connection settings.

## Backend Endpoints Used
- `GET /health`
- `GET /api/v1/family/relationships`
- `GET /api/v1/family/messages/sent`
- `POST /api/v1/family/messages`
- `GET /api/v1/family/messages/{id}/audio`
- `GET` / `PATCH /api/v1/memories/preferences`

> **Stage 7 Dependency:** `X-User-Id` is a temporary development-only boundary, **not** production authentication. Real user sign-in, QR-based family pairing, and account revocation belong to Stage 7.

## Local Development
```bash
cd dashboard
cp .env.example .env
npm install
npm run dev
```

## Tests & Production Build
```bash
cd dashboard
npm test
npm run build
```
