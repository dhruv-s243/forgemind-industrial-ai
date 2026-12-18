# API Contracts (`/api/v1`)

All endpoints return JSON (`application/json`) unless streaming or downloading files. Protected routes require `Authorization: Bearer <access_token>`.

## Error Envelope
```json
{
  "detail": "Human-readable error description",
  "error_code": "AUTH_FORBIDDEN",
  "request_id": "req-uuid"
}
```

## 1. System
- `GET /api/v1/health` -> `{ status, service, version, timestamp }`
- `GET /api/v1/ready` -> `{ status, checks: { database, redis, chromadb, sap } }`

## 2. Authentication & Users
- `POST /api/v1/auth/register` -> `{ email, username, full_name, password, department }` -> `201 UserResponse`
- `POST /api/v1/auth/login` -> `{ username_or_email, password }` -> `{ access_token, refresh_token, token_type, user }`
- `POST /api/v1/auth/refresh` -> `{ refresh_token }` -> `{ access_token, refresh_token, token_type }`
- `POST /api/v1/auth/logout` -> `{ refresh_token }` -> `200`
- `GET /api/v1/auth/me` -> `UserResponse`
- `PATCH /api/v1/auth/me` -> `{ full_name, department, password? }` -> `UserResponse`
- `GET /api/v1/auth/sessions` -> `List[SessionResponse]`
- `DELETE /api/v1/auth/sessions/{session_id}` -> `200`
- `GET /api/v1/users` (Admin/Manager) -> paginated `UserResponse`
- `PATCH /api/v1/users/{id}/role` (Admin) -> `{ role_name }` -> `UserResponse`
- `PATCH /api/v1/users/{id}/status` (Admin) -> `{ is_active }` -> `UserResponse`

## 3. Documents & OCR Intelligence
- `POST /api/v1/documents/upload` (multipart form: `file`, `title?`, `doc_category?`, `allowed_roles?`, `ocr_provider?`, `chunk_size?`, `chunk_overlap?`, `auto_index?`) -> `201 DocumentUploadResponse`
- `GET /api/v1/documents` (query: `page, page_size, search, category, verification_status`) -> `PaginatedResponse[DocumentResponse]`
- `GET /api/v1/documents/{id}` -> `DocumentDetailResponse` (includes jobs & extracted metadata)
- `POST /api/v1/documents/{id}/ocr` -> triggers/runs OCR extraction (`ocr_provider`)
- `POST /api/v1/documents/{id}/verify` (Admin/Manager/Engineer) -> `{ status: "verified" | "rejected", notes? }`
- `POST /api/v1/documents/{id}/reindex` -> `{ chunk_size?, chunk_overlap? }`
- `DELETE /api/v1/documents/{id}` (Admin/Manager) -> removes DB record, file, and ChromaDB vectors

## 4. AI Knowledge Assistant (RAG)
- `POST /api/v1/assistant/chat` -> `{ query, session_id?, doc_category?, top_k?, use_agents?, stream? }` -> `ChatResponse` (includes `answer`, `citations[]`, `agent_used`, `data_sources[]`, `execution_id`, `grounded`, `latency_ms`)
- `POST /api/v1/assistant/chat/stream` -> SSE stream (`text/event-stream`)
- `GET /api/v1/assistant/conversations` -> `List[ChatSessionResponse]`
- `GET /api/v1/assistant/conversations/{id}` -> `ChatSessionDetailResponse` (with messages)
- `DELETE /api/v1/assistant/conversations/{id}` -> `200`

## 5. SAP Integration (MM / PP / PM)
- `GET /api/v1/sap/health` -> `SAPHealthResponse`
- `GET /api/v1/sap/config` (Admin/Manager/Engineer) -> `List[SAPConfigResponse]` (no secrets)
- `POST /api/v1/sap/config` (Admin) -> create/update SAP connection config
- `POST /api/v1/sap/config/test` (Admin) -> tests active or specified SAP adapter
- `GET /api/v1/sap/materials` -> paginated materials (`is_simulated`, `data_source`)
- `GET /api/v1/sap/inventory` -> paginated inventory (`low_stock_only`, `plant`)
- `GET /api/v1/sap/purchase-orders` -> paginated POs (`status`)
- `GET /api/v1/sap/production-orders` -> paginated production orders (`status`)
- `GET /api/v1/sap/maintenance-orders` -> paginated maintenance orders (`status`, `equipment_id`)
- `GET /api/v1/sap/equipment` -> paginated equipment list
- `GET /api/v1/sap/logs` (Admin/Manager) -> paginated integration logs

## 6. AI Agents (LangGraph)
- `GET /api/v1/agents` -> list of registered LangGraph agents & capabilities
- `POST /api/v1/agents/run` -> `{ query, session_id?, target_agent?, require_approval_for_sensitive? }` -> `AgentExecutionResponse`
- `GET /api/v1/agents/executions` -> paginated `AgentExecutionResponse`
- `GET /api/v1/agents/executions/{id}` -> full execution trace + tool calls
- `POST /api/v1/agents/executions/{id}/approve` (Admin/Manager) -> `{ approved: bool, comment? }`

## 7. Analytics
- `GET /api/v1/analytics/overview` -> combined KPI summary
- `GET /api/v1/analytics/production` (query: `period=daily|weekly|monthly`) -> production trends, targets, achievement
- `GET /api/v1/analytics/inventory` -> stock health, low-stock alerts, consumption, PO status breakdown
- `GET /api/v1/analytics/maintenance` -> open orders, equipment status, repeated issues
- `GET /api/v1/analytics/ai` -> total queries, agent distribution, retrieval stats, failed queries, latency

## 8. Reports, Notifications, Audit & Settings
- `POST /api/v1/reports/generate` -> `{ report_type, export_format: "pdf"|"xlsx"|"csv", title?, filters? }` -> `ReportResponse`
- `GET /api/v1/reports` -> paginated `ReportResponse`
- `GET /api/v1/reports/{id}/download` -> `FileResponse`
- `GET /api/v1/notifications` -> paginated notifications + unread count
- `PATCH /api/v1/notifications/{id}/read` -> marks read
- `POST /api/v1/notifications/check-alerts` (Admin/Manager) -> evaluates low-stock / integration alerts
- `GET /api/v1/audit-logs` (Admin/Manager) -> paginated, filterable audit logs
- `GET /api/v1/settings` / `PATCH /api/v1/settings` (Admin) -> runtime AI/OCR/RAG/System settings
