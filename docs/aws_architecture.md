# Sakhie — AWS Production Architecture

Recommended cost-conscious, secure, maintainable AWS topology for Sakhie:

```mermaid
flowchart LR
  Mother["Mother's Android App\n(Kotlin + Compose)"] -->|HTTPS| ALB["Application Load Balancer\n(TLS via ACM)"]
  Son["Son's Browser\n(React / Vite)"] -->|HTTPS| CF["CloudFront CDN"]
  CF --> S3["Amazon S3\n(dashboard/dist)"]
  Son -->|HTTPS API| ALB
  ALB --> ECS["Amazon ECS Fargate\n(FastAPI Docker image)"]
  ECS --> RDS["Amazon RDS PostgreSQL 16\n(Private Subnet, Backups)"]
  ECS --> SM["AWS Secrets Manager\n(SARVAM, GROQ, JWT, DB URL)"]
  ECS --> CW["CloudWatch Logs & Alarms"]
  ECS -->|STT / Chat / TTS| Sarvam["Sarvam AI API"]
  ECS -->|Text Fallback| Groq["Groq API (qwen/qwen3.8-27b)"]
```

## Service Choices

- **ECS Fargate + ECR:** Runs the existing `backend/Dockerfile` container with zero server patching, health-check probing on `GET /health`, and simple horizontal scaling.
- **RDS PostgreSQL 16:** Managed persistence in a private subnet (ingress restricted to the ECS security group on port `5432`), automated daily backups, and Alembic schema migrations (`0012_stage10a_safety (head)`).
- **S3 + CloudFront:** Hosts `dashboard/dist` over HTTPS with SPA fallback routing (`403`/`404` → `/index.html`) so `/demo` resolves cleanly.
- **ALB + ACM:** Terminates TLS in front of FastAPI; redirects HTTP → HTTPS.
- **Secrets Manager:** Stores `DATABASE_URL`, `AUTH_JWT_SECRET`, `SARVAM_API_KEY`, and `GROQ_API_KEY` (never baked into Docker images).
- **CloudWatch:** Structured JSON logs (never logging API keys, JWTs, or private voice transcripts).
