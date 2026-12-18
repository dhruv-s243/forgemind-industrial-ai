from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "ForgeMind AI — Industrial Intelligence Platform"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_version: str = "1.0.0"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    # Security & JWT
    jwt_secret_key: str = "dev-insecure-change-me-before-production-64chars-minimum-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    rate_limit_per_minute: int = 120
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://localhost"

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/industrial_ai.db"
    sync_database_url: str = "sqlite:///./data/industrial_ai.db"

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # ChromaDB
    chroma_mode: Literal["persistent", "http", "ephemeral"] = "persistent"
    chroma_persist_dir: str = "./data/chroma"
    chroma_host: str = "localhost"
    chroma_port: int = 8000
    chroma_collection_name: str = "industrial_documents"

    # Storage
    upload_dir: str = "./data/uploads"
    reports_dir: str = "./data/reports"
    max_upload_size_mb: int = 25

    # OCR
    ocr_provider: Literal["auto", "tesseract", "paddleocr", "fallback"] = "auto"
    tesseract_cmd: str = "tesseract"

    # AI / LLM / Embeddings
    llm_provider: Literal["local_rule", "ollama", "openai"] = "local_rule"
    llm_model: str = "llama3.1:8b"
    ollama_base_url: str = "http://localhost:11434"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    embedding_provider: Literal["deterministic", "sentence_transformers", "ollama"] = "deterministic"
    embedding_model: str = "all-MiniLM-L6-v2"
    default_chunk_size: int = Field(default=800, ge=100, le=4000)
    default_chunk_overlap: int = Field(default=120, ge=0, le=1000)
    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_min_score: float = Field(default=0.15, ge=0.0, le=1.0)

    # SAP ERP
    sap_adapter_mode: Literal["mock", "odata"] = "mock"
    sap_base_url: str = "https://sap-s4.example.internal"
    sap_client: str = "100"
    sap_auth_type: Literal["basic", "oauth2", "api_key"] = "basic"
    sap_username: str = ""
    sap_password: str = ""
    sap_api_key: str = ""
    sap_timeout_seconds: int = 15
    sap_max_retries: int = 3
    sap_mm_service_path: str = "/sap/opu/odata/sap/API_MATERIAL_STOCK_SRV"
    sap_pp_service_path: str = "/sap/opu/odata/sap/API_PRODUCTION_ORDER_2_SRV"
    sap_pm_service_path: str = "/sap/opu/odata/sap/API_MAINTENANCEORDER"

    # Bootstrap Admin
    bootstrap_admin_email: str = "admin@industrial-ai.io"
    bootstrap_admin_username: str = "admin"
    bootstrap_admin_password: str = "ChangeMeAdmin123!"

    # Notifications
    notification_webhook_url: str = ""

    @field_validator("cors_origins")
    @classmethod
    def normalize_cors(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        for d in (self.upload_dir, self.reports_dir, self.chroma_persist_dir, "./data"):
            Path(d).mkdir(parents=True, exist_ok=True)

    def validate_production_readiness(self) -> list[str]:
        errors: list[str] = []
        if self.app_env == "production":
            if "change-me" in self.jwt_secret_key.lower() or len(self.jwt_secret_key) < 32:
                errors.append("JWT_SECRET_KEY must be a strong >=32 char secret in production.")
            if self.sap_adapter_mode == "odata" and not (self.sap_username or self.sap_api_key):
                errors.append("SAP credentials must be configured when SAP_ADAPTER_MODE=odata.")
        return errors


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
