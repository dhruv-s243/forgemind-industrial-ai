from fastapi import APIRouter

from app.api.v1 import agents, analytics, assistant, auth, documents, operations, reports, sap, system, users

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(documents.router)
api_router.include_router(assistant.router)
api_router.include_router(sap.router)
api_router.include_router(agents.router)
api_router.include_router(analytics.router)
api_router.include_router(reports.router)
api_router.include_router(operations.router)
