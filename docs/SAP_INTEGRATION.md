# SAP S/4HANA Integration Guide

## Overview
The platform integrates with SAP S/4HANA via a clean `SAPAdapterInterface` abstraction so business logic, LangGraph agents, and analytics dashboards never couple directly to mock data or OData transport details.

## Modes
1. **`mock` (Development & Testing)**: Uses `MockSAPAdapter` with realistic industrial manufacturing datasets across MM, PP, and PM. Every response explicitly sets:
   - `is_simulated: true`
   - `data_source: "simulated"`
2. **`odata` (Enterprise SAP S/4HANA)**: Uses `RealSAPODataAdapter` over `httpx.AsyncClient` with:
   - Configurable OData service URLs (`SAP_MM_SERVICE_PATH`, `SAP_PP_SERVICE_PATH`, `SAP_PM_SERVICE_PATH`)
   - Authentication (`basic`, `oauth2_client_credentials`, or `api_key`) via environment variables
   - Automatic `$top` / `$skip` pagination
   - Configurable timeout & exponential backoff retry
   - Read-only `GET` operations by default to protect enterprise ERP records

## Required SAP OData Services (When `SAP_ADAPTER_MODE=odata`)
| Domain | Standard SAP S/4HANA OData Service Example | Config Variable |
|---|---|---|
| SAP MM (Materials / Stock / PO) | `/sap/opu/odata/sap/API_MATERIAL_STOCK_SRV` / `API_PURCHASEORDER_PROCESS_SRV` | `SAP_MM_SERVICE_PATH` |
| SAP PP (Production Orders) | `/sap/opu/odata/sap/API_PRODUCTION_ORDER_2_SRV` | `SAP_PP_SERVICE_PATH` |
| SAP PM (Equipment / Maintenance) | `/sap/opu/odata/sap/API_MAINTENANCEORDER` / `API_EQUIPMENT` | `SAP_PM_SERVICE_PATH` |

## Security Controls
- Credentials (`SAP_USERNAME`, `SAP_PASSWORD`, `SAP_CLIENT_SECRET`, `SAP_API_KEY`) are read from environment variables only and never returned by any API endpoint or written to logs.
- Every SAP call records a row in `integration_logs` with endpoint, status code, latency, and `is_simulated`.
