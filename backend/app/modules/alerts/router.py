from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.alerts import service
from app.modules.alerts.schemas import (
    AlertListResponse,
    AlertResponse,
    AlertRuleListResponse,
    AlertRuleResponse,
    AlertRuleUpdateRequest,
    AlertUpdateRequest,
)

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=AlertListResponse)
def list_alerts(
    status: str | None = None,
    severity: str | None = None,
    page: int = 1,
    page_size: int = 20,
    include_demo: bool = True,
    db: Session = Depends(get_db),
) -> AlertListResponse:
    items, total = service.list_alerts(db, status=status, severity=severity, page=page, page_size=page_size, include_demo=include_demo)
    return AlertListResponse(
        items=[service.alert_response(db, item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/alerts/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: str, db: Session = Depends(get_db)) -> AlertResponse:
    alert = service.get_alert(db, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert 不存在")
    return service.alert_response(db, alert)


@router.patch("/alerts/{alert_id}", response_model=AlertResponse)
def update_alert(alert_id: str, payload: AlertUpdateRequest, db: Session = Depends(get_db)) -> AlertResponse:
    alert = service.get_alert(db, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert 不存在")
    updated = service.update_alert(db, alert, payload)
    if updated is None:
        raise HTTPException(status_code=400, detail="Alert 状态只支持 open、acknowledged、resolved")
    return service.alert_response(db, updated)


@router.get("/alert-rules", response_model=AlertRuleListResponse)
def list_alert_rules(
    page: int = 1,
    page_size: int = 20,
    include_demo: bool = True,
    db: Session = Depends(get_db),
) -> AlertRuleListResponse:
    items, total = service.list_alert_rules(db, page=page, page_size=page_size, include_demo=include_demo)
    return AlertRuleListResponse(
        items=[service.alert_rule_response(db, item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/alert-rules/{rule_id}", response_model=AlertRuleResponse)
def update_alert_rule(
    rule_id: str,
    payload: AlertRuleUpdateRequest,
    db: Session = Depends(get_db),
) -> AlertRuleResponse:
    rule = service.get_alert_rule(db, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Alert Rule 不存在")
    updated = service.update_alert_rule(db, rule, payload)
    if updated is None:
        raise HTTPException(status_code=400, detail="Alert Rule 严重级别不支持")
    return service.alert_rule_response(db, updated)
