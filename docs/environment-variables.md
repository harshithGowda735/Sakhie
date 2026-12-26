# Sakhie — Environment Variables Reference

All secrets live in local `.env` (gitignored) or AWS Secrets Manager / SSM Parameter Store in production. Never commit real values.

## Backend (`backend/` / Docker Compose)

| Variable | Controls | Required | Environment | Secret |
|---|---|---|---|---|
| `APP_NAME` | FastAPI display name | No | All | No |
| `APP_ENV` | `development`, `test`, or `production` | Yes | All | No |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR` | No | All | No |
| `SAKHIE_MOCK_MODE` | `true` disables live Sarvam calls | Yes | All (`false` in prod) | No |
| `DATABASE_URL` | PostgreSQL (or SQLite in dev/test) URL | Yes | All | Yes |
| `CORS_ORIGINS` | Comma-separated allowed web origins | Yes | All | No |
| `AUTH_JWT_SECRET` | HS256 JWT signing secret (>=32 chars in prod) | Yes (prod) | All | Yes |
| `AUTH_ACCESS_TOKEN_TTL_MINUTES` | Access token lifetime (default `30`) | No | All | No |
| `AUTH_REFRESH_TOKEN_TTL_DAYS` | Refresh token lifetime (default `14`) | No | All | No |
| `ALLOW_DEV_USER_HEADER` | `X-User-Id` dev helper (strictly forced `false` in prod) | No | Dev only | No |
| `SARVAM_API_KEY` | Sarvam STT/Chat/TTS auth key | Yes (live) | Prod/Live | Yes |
| `SARVAM_BASE_URL` | Default `https://api.sarvam.ai` | No | All | No |
| `SARVAM_STT_MODEL` | Default `saaras:v4` | No | All | No |
| `SARVAM_CHAT_MODEL` | Default `sarvam-105b-conversations` | No | All | No |
| `SARVAM_TTS_MODEL` | Default `bulbul:v3` | No | All | No |
| `SARVAM_TTS_SPEAKER_KN` | Kannada speaker (live-verified: `rupali`) | No | All | No |
| `SARVAM_TTS_SPEAKER_HI` | Hindi speaker (`ritu`) | No | All | No |
| `SARVAM_TTS_SPEAKER_EN` | English speaker (`priya`) | No | All | No |
| `SARVAM_TTS_SAMPLE_RATE` | Default `24000` | No | All | No |
| `MAIN_BRAIN` | Primary text reasoning provider (`sarvam`) | No | All | No |
| `FALLBACK` | Fallback text reasoning provider (`groq`) | No | All | No |
| `SCREEN_AGENT` | Tool-selection provider (`sarvam`) | No | All | No |
| `USE_OPENAI` | Disabled (`no`) | No | All | No |
| `GROQ_API_KEY` | Groq fallback key (text reasoning only) | Optional | Prod/Live | Yes |
| `GROQ_BASE_URL` | Default `https://api.groq.com/openai/v1` | No | All | No |
| `GROQ_MODEL` | Verified model: `qwen/qwen3.8-27b` | Optional | Prod/Live | No |
| `VOICE_MESSAGE_STORAGE_DIR` | Local dev storage path for genuine voice notes | No | Dev | No |
| `MOBILITY_BECKN_BAP_URI` | ONDC/Beckn BAP endpoint (pending onboarding) | Optional | Future prod | No |
| `MOBILITY_BECKN_API_KEY` | ONDC/Beckn signing/API key | Optional | Future prod | Yes |
| `MOBILITY_BECKN_SUBSCRIBER_ID` | ONDC/Beckn subscriber ID | Optional | Future prod | No |

## Dashboard (`dashboard/`)

| Variable | Controls | Required | Environment | Secret |
|---|---|---|---|---|
| `VITE_API_BASE_URL` | Production backend HTTPS URL | Yes (prod) | Build-time | No |
| `VITE_DEV_USER_ID` | Optional local dev header | No | Dev only | No |

## Android (`android/app/build.gradle.kts`)

| Gradle Property / Env | Controls | Default |
|---|---|---|
| `SAKHIE_API_BASE_URL` | Backend base URL baked into `BuildConfig` | `http://10.0.2.2:8000` |
| `SAKHIE_DEV_USER_ID` | Optional dev identity property | `mother-demo-01` |
