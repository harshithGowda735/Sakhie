# Sakhie — Final Release Checklist (Stage 15)

- [x] Branch is `main`, clean working tree, no feature branches.
- [x] Secret scan clean (zero `.env`, `.pem`, `.key`, keystores, or API keys tracked).
- [x] Production HTTP security headers enabled (`backend/app/main.py`).
- [x] `X-User-Id` dev header strictly disabled in production (`APP_ENV=production`).
- [x] Strong `AUTH_JWT_SECRET` enforced in production.
- [x] Interactive isolated `/demo` walkthrough verified (zero backend requests).
- [x] `EmergencyAssistCard` and `TravelActionCard` wired into `HomeScreen.kt`.
- [x] GitHub Actions CI workflow added (`.github/workflows/ci.yml`).
- [x] World-class `README.md`, `docs/environment-variables.md`, `docs/aws_architecture.md`, `docs/aws_deployment.md`, `docs/production_verification.md`.
- [ ] AWS CLI installed & live ECS/RDS/S3/CloudFront deployment executed (**BLOCKED** — awaiting AWS access/approval).
- [ ] ONDC/Beckn BAP onboarding credentials (**BLOCKED** — external dependency).
- [ ] FCM/APNs push notification credentials (**BLOCKED** — external dependency).
- [ ] Signed release APK/AAB (**BLOCKED** — awaiting signing keystore configuration).
