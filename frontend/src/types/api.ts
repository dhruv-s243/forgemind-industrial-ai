export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: "admin" | "manager" | "engineer" | "viewer" | string;
  permissions: string[];
  department: string;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface DocumentJob {
  id: string;
  document_id: string;
  job_type: string;
  status: string;
  ocr_provider: string | null;
  extracted_text_preview: string | null;
  structured_output: Record<string, unknown>;
  error_message: string | null;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  title: string;
  filename: string;
  content_type: string;
  file_size: number;
  doc_category: string;
  classification: string;
  verification_status: "pending_review" | "verified" | "rejected" | string;
  verification_notes: string | null;
  allowed_roles: string[];
  extracted_metadata: Record<string, unknown>;
  chunk_count: number;
  chunk_size: number;
  chunk_overlap: number;
  indexed_at: string | null;
  created_at: string;
  updated_at: string;
  jobs?: DocumentJob[];
}

export interface Citation {
  document_id: string;
  filename: string;
  title: string;
  chunk_index: number;
  page_number: number | null;
  score: number;
  excerpt: string;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations: Citation[];
  agent_used: string | null;
  data_sources: string[];
  execution_id: string | null;
  grounded: boolean;
  latency_ms: number | null;
  created_at: string;
}

export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages?: ChatMessage[];
}

export interface ChatResponse {
  session_id: string;
  message: ChatMessage;
  citations: Citation[];
  agent_used: string;
  data_sources: string[];
  execution_id: string | null;
  grounded: boolean;
  latency_ms: number;
}

export interface SAPHealth {
  status: string;
  adapter_mode: string;
  is_simulated: boolean;
  data_source: string;
  base_url: string;
  latency_ms: number;
  message: string;
  checked_at: string;
}

export interface SAPConfig {
  id: string;
  name: string;
  adapter_mode: "mock" | "odata";
  base_url: string;
  auth_type: "basic" | "oauth2" | "api_key";
  sap_client: string;
  timeout_seconds: number;
  max_retries: number;
  mm_service_path: string;
  pp_service_path: string;
  pm_service_path: string;
  is_active: boolean;
  last_health_status: string;
  last_checked_at: string | null;
}

export interface SAPDataEnvelope {
  items: Record<string, unknown>[];
  total: number;
  limit: number;
  offset: number;
  is_simulated: boolean;
  data_source: string;
}

export interface AgentInfo {
  name: string;
  display_name: string;
  description: string;
  capabilities: string[];
  data_sources: string[];
}

export interface AgentExecution {
  id: string;
  user_id: string;
  session_id: string | null;
  query: string;
  supervisor_route: string;
  agents_invoked: string[];
  tool_calls: Record<string, unknown>[];
  trace_steps: { step: string; status: string; detail: string }[];
  status: string;
  requires_approval: boolean;
  approval_status: string | null;
  approval_comment: string | null;
  final_answer: string | null;
  error_message: string | null;
  duration_ms: number;
  created_at: string;
}

export interface ReportItem {
  id: string;
  title: string;
  report_type: string;
  export_format: "pdf" | "xlsx" | "csv";
  filters: Record<string, unknown>;
  data_source: string;
  file_size: number;
  status: string;
  source_references: string[];
  created_at: string;
}

export interface NotificationItem {
  id: string;
  category: string;
  severity: string;
  title: string;
  message: string;
  source: string;
  is_read: boolean;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  user_id: string | null;
  username: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  ip_address: string | null;
  status: string;
  details: Record<string, unknown>;
  created_at: string;
}
