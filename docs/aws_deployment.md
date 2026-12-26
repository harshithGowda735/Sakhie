# Sakhie — AWS Deployment & Rollback Guide

> **Status:** Ready to execute. Live deployment on this workstation is currently **BLOCKED** because `aws` CLI is not installed and no AWS credentials are configured. No AWS resources have been created or purchased.

## Prerequisites

1. AWS CLI v2 installed and authenticated (`aws sts get-caller-identity`).
2. Existing ECR repository, RDS PostgreSQL 16 instance, ECS Fargate cluster/service, ALB, S3 bucket, and CloudFront distribution.
3. Secrets populated in AWS Secrets Manager (`APP_ENV=production`, `SAKHIE_MOCK_MODE=false`, `ALLOW_DEV_USER_HEADER=false`, strong `AUTH_JWT_SECRET` >= 32 chars, `DATABASE_URL`, `SARVAM_API_KEY`, `GROQ_API_KEY`, `GROQ_MODEL=qwen/qwen3.8-27b`, `CORS_ORIGINS`).

## 1. Build & Push Backend Image

```bash
aws ecr get-login-password --region <REGION> | docker login --username AWS --password-stdin <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com
docker build -t sakhie-backend:release ./backend
docker tag sakhie-backend:release <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com/sakhie-backend:release
docker push <ACCOUNT>.dkr.ecr.<REGION>.amazonaws.com/sakhie-backend:release
```

## 2. Run Production Database Migration

```bash
alembic upgrade head
alembic current  # Expect: 0012_stage10a_safety (head)
```

## 3. Deploy Dashboard (`dashboard/dist`)

```bash
cd dashboard
VITE_API_BASE_URL=https://<YOUR_API_DOMAIN> npm run build
aws s3 sync dist/ s3://<YOUR_BUCKET>/ --delete
aws cloudfront create-invalidation --distribution-id <DIST_ID> --paths "/*"
```

## 4. Verify Production

- `GET https://<YOUR_API_DOMAIN>/health` -> `{"status":"ok","environment":"production","mock_mode":false,"database":"connected"}`
- `GET https://<YOUR_WEB_DOMAIN>/` and `/demo` -> HTTP 200, zero `localhost` references.
- Verify CORS allowlist and security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`).

## 5. Rollback Procedure

- **Backend:** Re-point the ECS service task definition to the previous verified ECR image digest and wait for ALB target health checks.
- **Dashboard:** Restore the previous S3 versioned snapshot and run CloudFront invalidation `/*`.
- **Database:** Take an RDS snapshot before migrations; revert only with `alembic downgrade -1` if schema changes are backward-compatible.
