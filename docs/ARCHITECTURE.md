# Industrial AI Intelligence Platform — System Architecture

## 1. Requirements Analysis

The Industrial AI Intelligence Platform (Enterprise Edition) unifies enterprise document intelligence (OCR + RAG), SAP S/4HANA operational ERP data (MM, PP, PM), LangGraph multi-agent orchestration, industrial analytics, automated report generation, background job processing, and RBAC-secured enterprise governance into a single containerized web application.

### Key Non-Functional & Security Constraints
- **Zero Hardcoded Secrets / Zero Fabricated Citations**: All RAG answers must only cite retrieved chunk metadata (`document_id`, `filename`, `page_number`, `chunk_index`, `score`). When retrieval scores fall below threshold or context is absent, the system explicitly states information is unavailable.
- **Simulated vs. Live SAP Isolation**: Every SAP response carries `data_source: "simulated" | "sap_odata"` and `is_simulated: bool`. `MockSAPAdapter` implements the exact `SAPAdapterInterface` contract used by `RealSAPODataAdapter`.
- **RBAC Enforcement Before Data Access**: Permissions (`admin`, `manager`, `engineer`, `viewer`) are checked in FastAPI dependencies *and* propagated to RAG metadata filters (`allowed_roles`) and SAP/Agent tool execution wrappers.
- **Local-First Runnable**: Supports deterministic local embeddings (`sentence-transformers` or deterministic hash fallback in offline/test mode), local ChromaDB persistent vector store, Ollama / local rule-assisted LLM provider, and OpenAI-compatible cloud LLM APIs.
- **Prompt Injection Defense**: Uploaded documents and retrieved chunks are wrapped in explicit untrusted-data delimiters and sanitized against instruction override patterns before entering LLM prompts.

---

## 2. System Architecture & Component Dependencies

```
+-----------------------------------------------------------------------------+
|                        Client Browser (React + Vite + TS)                   |
|  Tailwind CSS | Recharts | Axios (JWT Refresh Interceptor) | React Router   |
+--------------------------------------+--------------------------------------+
                                       | HTTPS / HTTP (:80 / :5173)
                                       v
+-----------------------------------------------------------------------------+
|                           Nginx Reverse Proxy                               |
|        /api/* -> FastAPI (:8000)     |     /* -> React SPA (:80/:3000)      |
+--------------------------------------+--------------------------------------+
                                       |
                                       v
+-----------------------------------------------------------------------------+
|                        FastAPI Backend (/api/v1/*)                          |
|  Security Middleware (CORS, Rate Limiter, Security Headers, Request ID)     |
|  +---------------+  +---------------+  +----------------+  +--------------+ |
|  | Auth & RBAC   |  | Document &    |  | RAG & LangGraph|  | SAP Service  | |
|  | JWT + Audit   |  | OCR Pipeline  |  | Agent Engine   |  | Layer        | |
|  +-------+-------+  +-------+-------+  +-------+--------+  +------+-------+ |
|          |                  |                  |                  |         |
+----------+------------------+------------------+------------------+---------+
           |                  |                  |                  |
           v                  v                  v                  v
+----------------+  +------------------+  +-------------+  +------------------+
|  PostgreSQL    |  |    ChromaDB      |  |    Redis    |  | SAP S/4HANA /    |
| (App State,    |  | (Vector Chunks,  |  | (Broker,    |  | MockSAPAdapter   |
|  Users, Audit, |  |  Embeddings,     |  |  RateLimit, |  | (OData v2/v4     |
|  Jobs, Reports)|  |  Role Filters)   |  |  Cache)     |  |  MM / PP / PM)   |
+----------------+  +------------------+  +------+------+  +------------------+
                                                 |
                                                 v
                                       +-------------------+
                                       |  Celery Worker /  |
                                       |  Beat Scheduler   |
                                       | (OCR, Indexing,   |
                                       |  Reports, Alerts) |
                                       +-------------------+
```

### Component Dependency Graph
- `api/` -> `services/`, `schemas/`, `core/security.py`, `core/deps.py`
- `services/` -> `repositories/`, `integrations/sap/`, `ai/rag/`, `ai/agents/`, `workers/`
- `ai/agents/` -> `ai/rag/`, `integrations/sap/`, `ai/llm/`, `services/audit_service.py`
- `ai/rag/` -> `ai/embeddings/`, `ai/llm/`, `chromadb`
- `services/document_processor.py` -> OCR providers (`TesseractOCRProvider`, `PaddleOCRProvider`, `FallbackOCRProvider`) + parsers (`pypdf`, `python-docx`, `openpyxl`, `csv`)
- `workers/` -> `services/document_processor.py`, `ai/rag/`, `services/report_service.py`, `services/notification_service.py`

---

## 3. Database Schema Overview (PostgreSQL + Alembic)

1. `roles` (`id`, `name`, `description`, `created_at`, `updated_at`)
2. `permissions` (`id`, `code`, `description`, `created_at`, `updated_at`)
3. `role_permissions` (`role_id`, `permission_id`)
4. `users` (`id`, `email`, `username`, `full_name`, `hashed_password`, `role_id`, `is_active`, `department`, `last_login_at`, `created_at`, `updated_at`)
5. `user_sessions` (`id`, `user_id`, `refresh_token_jti`, `ip_address`, `user_agent`, `expires_at`, `revoked_at`, `created_at`, `updated_at`)
6. `documents` (`id`, `title`, `filename`, `content_type`, `file_size`, `storage_path`, `sha256_hash`, `doc_category`, `classification`, `verification_status`, `verified_by_id`, `allowed_roles`, `extracted_metadata`, `chunk_count`, `indexed_at`, `uploaded_by_id`, `created_at`, `updated_at`)
7. `document_processing_jobs` (`id`, `document_id`, `job_type`, `status`, `ocr_provider`, `extracted_text_preview`, `structured_output`, `error_message`, `celery_task_id`, `started_at`, `completed_at`, `created_at`, `updated_at`)
8. `chat_sessions` (`id`, `user_id`, `title`, `context_filters`, `created_at`, `updated_at`)
9. `chat_messages` (`id`, `session_id`, `role`, `content`, `citations`, `agent_used`, `data_sources`, `execution_id`, `latency_ms`, `created_at`, `updated_at`)
10. `agent_executions` (`id`, `user_id`, `session_id`, `query`, `supervisor_route`, `agents_invoked`, `tool_calls`, `status`, `requires_approval`, `approval_status`, `approved_by_id`, `final_answer`, `error_message`, `duration_ms`, `trace_steps`, `created_at`, `updated_at`)
11. `sap_configurations` (`id`, `name`, `adapter_mode`, `base_url`, `auth_type`, `client_id`, `sap_client`, `timeout_seconds`, `max_retries`, `mm_service_path`, `pp_service_path`, `pm_service_path`, `is_active`, `last_health_status`, `last_checked_at`, `created_at`, `updated_at`) — secrets are stored exclusively via environment variables (`SAP_USERNAME`, `SAP_PASSWORD`, `SAP_API_KEY`) or encrypted reference keys, never plaintext in responses.
12. `integration_logs` (`id`, `config_id`, `domain`, `endpoint`, `method`, `status_code`, `is_simulated`, `latency_ms`, `success`, `error_detail`, `requested_by_id`, `created_at`, `updated_at`)
13. `notifications` (`id`, `user_id`, `category`, `severity`, `title`, `message`, `source`, `is_read`, `metadata_json`, `created_at`, `updated_at`)
14. `reports` (`id`, `title`, `report_type`, `export_format`, `filters`, `data_source`, `file_path`, `file_size`, `generated_by_id`, `status`, `source_references`, `created_at`, `updated_at`)
15. `audit_logs` (`id`, `user_id`, `action`, `resource_type`, `resource_id`, `ip_address`, `status`, `details`, `created_at`, `updated_at`)

---

## 4. SAP Adapter Architecture

- `SAPAdapterInterface` (ABC in `backend/app/integrations/sap/base.py`):
  - `health_check() -> SAPHealthResponse`
  - `get_materials(search, limit, offset) -> SAPListResponse`
  - `get_inventory(material_id, plant, low_stock_only, limit, offset) -> SAPListResponse`
  - `get_purchase_orders(status, vendor, limit, offset) -> SAPListResponse`
  - `get_goods_receipts(po_number, limit, offset) -> SAPListResponse`
  - `get_material_movements(material_id, limit, offset) -> SAPListResponse`
  - `get_production_orders(status, plant, limit, offset) -> SAPListResponse`
  - `get_production_metrics(days) -> ProductionMetricsResponse`
  - `get_maintenance_notifications(priority, status, limit, offset) -> SAPListResponse`
  - `get_maintenance_orders(status, equipment_id, limit, offset) -> SAPListResponse`
  - `get_equipment(status, limit, offset) -> SAPListResponse`
- `MockSAPAdapter`: Provides deterministic, rich, realistic manufacturing data (CNC lathes, industrial compressors, hydraulic presses, raw steel alloys, bearings, valves) tagged with `is_simulated=True, data_source="simulated"`.
- `RealSAPODataAdapter`: Uses `httpx.AsyncClient` with configurable OData v2/v4 service paths, Basic/OAuth2/APIKey auth from environment config, exponential backoff retries, timeout handling, `$top`/`$skip` pagination, and structured `IntegrationLog` persistence. Fails cleanly with descriptive `SAPConnectionError` when unconfigured or unreachable.

---

## 5. RAG & LangGraph Multi-Agent Workflow

### Document Ingestion & OCR (Decoupled)
1. **Upload & Validate**: Check MIME type, extension allowlist (`pdf, docx, txt, csv, xlsx, png, jpg, jpeg, tiff`), max file size, SHA-256 deduplication metadata.
2. **Document Intelligence Service (`document_processor.py`)**: Extracts raw text, tables, document classification (`SOP`, `Maintenance Manual`, `Safety Spec`, `Inventory Sheet`, `Production Log`, `General`), and structured JSON metadata. Uses pluggable OCR (`tesseract`, `paddleocr`, or `auto` fallback) for images/scanned PDFs. Supports verification workflow (`pending_review -> verified / rejected`).
3. **RAG Indexing Service (`rag/indexer.py`)**: Cleans/normalizes text, applies configurable chunking (`chunk_size`, `chunk_overlap`), sanitizes prompt-injection patterns, embeds via `EmbeddingProvider` (`sentence-transformers`, `ollama`, or `deterministic-local` for offline/CI), and upserts into ChromaDB with metadata (`document_id`, `filename`, `doc_category`, `allowed_roles`, `page_number`, `chunk_index`).

### LangGraph Multi-Agent Supervisor Graph
- **State (`AgentState`)**: `query`, `user_context` (role, user_id), `intent`, `selected_agents`, `rag_results`, `sap_results`, `analytics_results`, `report_results`, `tool_calls`, `trace_steps`, `requires_approval`, `approval_status`, `final_answer`, `citations`, `data_sources`, `error`.
- **Nodes**:
  1. `supervisor_node`: Classifies intent and selects 1+ specialized agents (supports multi-agent synthesis, e.g., Production Delay = Production Analysis + Document Research).
  2. `document_research_node`: Queries RAG vector store filtered by user role.
  3. `inventory_intelligence_node`: Queries SAP MM (`inventory`, `materials`, `purchase_orders`, `movements`).
  4. `production_analysis_node`: Queries SAP PP (`production_orders`, `production_metrics`).
  5. `maintenance_assistant_node`: Queries SAP PM (`equipment`, `maintenance_orders`, `notifications`) + maintenance SOPs.
  6. `report_generation_node`: Generates structured operational summary / triggers export (with human-approval gate if flagged as sensitive/bulk action).
  7. `synthesizer_node`: Combines verified findings, enforces citation integrity and simulated/live labeling, generates structured answer.

---

## 6. Implementation Roadmap (Phases 1–10)
- **Phase 1**: Architecture, docs, monorepo structure, `.env.example`, `.gitignore`.
- **Phase 2**: Core config, SQLAlchemy models, Alembic migrations, Auth/JWT/RBAC, User & Audit APIs.
- **Phase 3 (Backend/Frontend sync)**: Document OCR & RAG Pipeline + ChromaDB + embeddings + LLM provider abstraction.
- **Phase 4**: SAP Adapter Interface + `MockSAPAdapter` + `RealSAPODataAdapter` + SAP APIs.
- **Phase 5**: LangGraph Multi-Agent Supervisor + 5 specialized agents + execution tracing + human approval.
- **Phase 6**: Analytics engine + PDF/XLSX/CSV Report Generator + Celery/Redis workers + Notifications.
- **Phase 7**: React + TypeScript + Tailwind + Recharts enterprise frontend (all 15 pages).
- **Phase 8**: Dockerfiles, `docker-compose.yml`, Nginx reverse proxy, GitHub Actions CI & CD.
- **Phase 9 & 10**: Comprehensive Pytest + Vitest/React Testing Library suites, Ruff/ESLint/TSC checks, integration verification, final documentation.
