from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.dashboard.schemas import DashboardOverviewResponse
from app.modules.dashboard.service import dashboard_overview_response

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview(include_demo: bool = True, db: Session = Depends(get_db)) -> DashboardOverviewResponse:
    return dashboard_overview_response(db, include_demo=include_demo)
