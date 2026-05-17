from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.reports import service
from app.modules.reports.schemas import ReportCreateRequest, ReportListResponse, ReportResponse

router = APIRouter(tags=["reports"])


@router.get("/reports", response_model=ReportListResponse)
def list_reports(
    report_type: str | None = None,
    page: int = 1,
    page_size: int = 20,
    include_demo: bool = True,
    db: Session = Depends(get_db),
) -> ReportListResponse:
    items, total = service.list_reports(db, report_type=report_type, page=page, page_size=page_size, include_demo=include_demo)
    return ReportListResponse(
        items=[service.report_response(db, item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/reports", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def create_report(payload: ReportCreateRequest, db: Session = Depends(get_db)) -> ReportResponse:
    report = service.create_report(db, payload)
    if report is None:
        raise HTTPException(status_code=404, detail="Report 关联对象不存在")
    return service.report_response(db, report)


@router.get("/reports/{report_id}", response_model=ReportResponse)
def get_report(report_id: str, db: Session = Depends(get_db)) -> ReportResponse:
    report = service.get_report(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report 不存在")
    return service.report_response(db, report)
