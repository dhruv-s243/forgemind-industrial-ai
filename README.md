# ForgeMind AI — Industrial Intelligence Platform (Enterprise Edition)

An end-to-end enterprise AI platform for manufacturing operations, combining **ChromaDB RAG**, **OCR & Document Intelligence**, **SAP S/4HANA ERP integration (MM / PP / PM)**, **LangGraph Multi-Agent Orchestration**, **Industrial Analytics**, **PDF/XLSX/CSV Report Generation**, **Celery/Redis Background Jobs**, and **RBAC Security**.

## Architecture & Modules
- **Authentication & RBAC**: JWT access + refresh token rotation, bcrypt password hashing, `Admin`, `Manager`, `Engineer`, and `Viewer` roles, session management, and immutable audit logs.
- **Document Intelligence & RAG**: Multi-format ingestion (`PDF`, `DOCX`, `TXT`, `CSV`, `XLSX`, `PNG/JPG/TIFF`), decoupled pluggable OCR (`Tesseract`, `PaddleOCR`, `Fallback`), document classification, verification workflow, configurable chunking, role-filtered ChromaDB retrieval, and strict non-fabricated citations.
- **SAP ERP Integration**: Unified `SAPAdapterInterface` with `MockSAPAdapter` (explicitly flagged `is_simulated: true`) and read-only `RealSAPODataAdapter` (OData v2/v4 with retries, timeout handling, pagination, and integration logging).
- **LangGraph Multi-Agent System**: Supervisor routing across `Document Research`, `Inventory Intelligence`, `Production Analysis`, `Maintenance Assistant`, and `Report Generation` agents with execution traces and Manager/Admin human approval gates.
- **Analytics & Reporting**: Backend-driven Recharts dashboards (Production, Inventory, Maintenance, AI Telemetry) and downloadable PDF, Excel (`.xlsx`), and CSV exports.
- **DevOps**: Dockerfiles, Docker Compose, Nginx reverse proxy, and GitHub Actions CI/CD workflows.

## Quick Start (Docker Compose)
```bash
cp .env.example .env
docker compose up --build
```
Access the platform at `http://localhost` (or Swagger API docs at `http://localhost/api/v1/docs`).

Default development bootstrap admin (configure in `.env` before production):
- Username: `admin`
- Password: `ChangeMeAdmin123!`

## Local Development (Without Docker)
### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```
### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Running Tests & Quality Checks
### Backend
```bash
cd backend
ruff check app tests
pytest -v
```
### Frontend
```bash
cd frontend
npm run lint
npx tsc --noEmit
npm test
npm run build
```

## Documentation
- [System Architecture](docs/ARCHITECTURE.md)
- [API Contracts](docs/API_CONTRACTS.md)
- [SAP Integration Guide](docs/SAP_INTEGRATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
