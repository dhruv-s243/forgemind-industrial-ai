from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SAPHealthResponse(BaseModel):
    status: str
    adapter_mode: str
    is_simulated: bool
    data_source: str
    base_url: str
    latency_ms: int
    message: str
    checked_at: datetime


class SAPDataEnvelope(BaseModel):
    items: list[dict[str, Any]]
    total: int
    limit: int
    offset: int
    is_simulated: bool
    data_source: str


class SAPConfigResponse(BaseModel):
    id: str
    name: str
    adapter_mode: str
    base_url: str
    auth_type: str
    sap_client: str
    timeout_seconds: int
    max_retries: int
    mm_service_path: str
    pp_service_path: str
    pm_service_path: str
    is_active: bool
    last_health_status: str
    last_checked_at: datetime | None
    updated_at: datetime

    model_config = {"from_attributes": True}


class SAPConfigUpdateRequest(BaseModel):
    name: str = Field(default="Default SAP S/4HANA Profile", max_length=100)
    adapter_mode: str = Field(pattern=r"^(mock|odata)$")
    base_url: str = Field(min_length=4, max_length=255)
    auth_type: str = Field(default="basic", pattern=r"^(basic|oauth2|api_key)$")
    sap_client: str = Field(default="100", max_length=16)
    timeout_seconds: int = Field(default=15, ge=2, le=120)
    max_retries: int = Field(default=3, ge=0, le=10)
    mm_service_path: str = Field(max_length=255)
    pp_service_path: str = Field(max_length=255)
    pm_service_path: str = Field(max_length=255)


class IntegrationLogResponse(BaseModel):
    id: str
    domain: str
    endpoint: str
    method: str
    status_code: int
    is_simulated: bool
    latency_ms: int
    success: bool
    error_detail: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
