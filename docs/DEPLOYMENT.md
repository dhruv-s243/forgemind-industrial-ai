# Deployment & Operations Guide

## 1. Local Docker Compose Startup
```bash
cp .env.example .env
docker compose up --build
```
Services started:
- **Nginx Reverse Proxy**: `http://localhost:80` (`/api/v1/*` -> FastAPI, `/*` -> React SPA)
- **FastAPI Backend**: `http://localhost:8000` (Swagger UI at `/api/v1/docs`)
- **Celery Worker**: Background OCR, RAG indexing, scheduled reports, and low-stock alert checks
- **PostgreSQL 16**: Persistent relational database (`postgres_data` volume)
- **Redis 7**: Celery broker/result backend
- **ChromaDB**: Persistent vector storage (`chroma_data` volume)

## 2. Production / AWS Deployment
1. Configure GitHub Repository Secrets:
   - `DEPLOY_HOST`: Target EC2 / ECS / VM hostname
   - `DEPLOY_USER`: SSH deployment user
   - `DEPLOY_SSH_KEY`: Private SSH key for deployment host
2. Set GitHub Variable `DEPLOY_ENABLED=true` on the production environment.
3. On target host `/opt/industrial-ai-platform/.env`:
   - Set `APP_ENV=production`
   - Generate a strong 64-char `JWT_SECRET_KEY`
   - Configure PostgreSQL RDS / container credentials
   - Configure `SAP_ADAPTER_MODE=odata` and SAP credentials when connecting to live S/4HANA
4. `.github/workflows/deploy.yml` enforces the CI test gate (`ci.yml`) before building/pushing tagged images to `ghcr.io`, pulling onto the host, executing `alembic upgrade head`, and verifying `GET /api/v1/ready`.
