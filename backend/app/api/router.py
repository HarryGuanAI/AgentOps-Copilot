from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.agents.router import router as agents_router
from app.modules.alerts.router import router as alerts_router
from app.modules.copilot.router import router as copilot_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.evaluations.router import router as evaluations_router
from app.modules.ingest.router import router as ingest_router
from app.modules.reports.router import router as reports_router
from app.modules.runs.router import router as runs_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(ingest_router)
api_router.include_router(dashboard_router)
api_router.include_router(agents_router)
api_router.include_router(runs_router)
api_router.include_router(evaluations_router)
api_router.include_router(copilot_router)
api_router.include_router(alerts_router)
api_router.include_router(reports_router)
