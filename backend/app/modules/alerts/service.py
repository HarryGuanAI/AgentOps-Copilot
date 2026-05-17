from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.agents.models import Agent
from app.modules.alerts.models import Alert, AlertRule
from app.modules.alerts.schemas import (
    AgentSummary,
    AlertResponse,
    AlertRuleResponse,
    AlertRuleSummary,
    AlertRuleUpdateRequest,
    AlertUpdateRequest,
    RunSummary,
)
from app.modules.runs.models import Run
from app.shared.time import utc_now
from app.shared.demo_scope import exclude_demo_agents, exclude_demo_records


ALERT_STATUSES = {"open", "acknowledged", "resolved"}
ALERT_SEVERITIES = {"info", "warning", "critical"}


def list_alerts(
    session: Session,
    *,
    status: str | None,
    severity: str | None,
    page: int,
    page_size: int,
    include_demo: bool = True,
) -> tuple[list[Alert], int]:
    statement = select(Alert)
    if not include_demo:
        statement = statement.outerjoin(Agent, Agent.id == Alert.agent_id).where(
            exclude_demo_records(Alert),
            or_(Alert.agent_id.is_(None), exclude_demo_agents(Agent)),
        )
    if status:
        statement = statement.where(Alert.status == status)
    if severity:
        statement = statement.where(Alert.severity == severity)

    total = session.scalar(select(func.count()).select_from(statement.subquery())) or 0
    items = list(
        session.scalars(statement.order_by(Alert.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    )
    return items, total


def get_alert(session: Session, alert_id: str) -> Alert | None:
    return session.get(Alert, alert_id)


def update_alert(session: Session, alert: Alert, payload: AlertUpdateRequest) -> Alert | None:
    if payload.status not in ALERT_STATUSES:
        return None

    now = utc_now()
    alert.status = payload.status
    if payload.status == "open":
        alert.acknowledged_at = None
        alert.resolved_at = None
    elif payload.status == "acknowledged":
        alert.acknowledged_at = alert.acknowledged_at or now
        alert.resolved_at = None
    elif payload.status == "resolved":
        alert.acknowledged_at = alert.acknowledged_at or now
        alert.resolved_at = alert.resolved_at or now

    session.commit()
    session.refresh(alert)
    return alert


def list_alert_rules(session: Session, *, page: int, page_size: int, include_demo: bool = True) -> tuple[list[AlertRule], int]:
    base = select(AlertRule)
    if not include_demo:
        base = base.outerjoin(Agent, Agent.id == AlertRule.agent_id).where(
            exclude_demo_records(AlertRule),
            or_(AlertRule.agent_id.is_(None), exclude_demo_agents(Agent)),
        )
    statement = base.order_by(AlertRule.rule_type.asc(), AlertRule.id.asc())
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = list(session.scalars(statement.offset((page - 1) * page_size).limit(page_size)))
    return items, total


def get_alert_rule(session: Session, rule_id: str) -> AlertRule | None:
    return session.get(AlertRule, rule_id)


def update_alert_rule(session: Session, rule: AlertRule, payload: AlertRuleUpdateRequest) -> AlertRule | None:
    if payload.severity is not None and payload.severity not in ALERT_SEVERITIES:
        return None

    if payload.enabled is not None:
        rule.enabled = payload.enabled
    if payload.thresholds is not None:
        rule.thresholds = payload.thresholds
    if payload.window_minutes is not None:
        rule.window_minutes = payload.window_minutes
    if payload.severity is not None:
        rule.severity = payload.severity

    session.commit()
    session.refresh(rule)
    return rule


def alert_response(session: Session, alert: Alert) -> AlertResponse:
    agent = session.get(Agent, alert.agent_id) if alert.agent_id else None
    run = session.get(Run, alert.run_id) if alert.run_id else None
    rule = session.get(AlertRule, alert.rule_id) if alert.rule_id else None
    return AlertResponse(
        id=alert.id,
        agent_id=alert.agent_id,
        run_id=alert.run_id,
        rule_id=alert.rule_id,
        alert_type=alert.alert_type,
        severity=alert.severity,
        status=alert.status,
        title=alert.title,
        description=alert.description,
        evidence=alert.evidence,
        suggested_actions=alert.suggested_actions,
        acknowledged_at=alert.acknowledged_at,
        resolved_at=alert.resolved_at,
        created_at=alert.created_at,
        updated_at=alert.updated_at,
        agent=_agent_summary(agent) if agent else None,
        run=_run_summary(run) if run else None,
        rule=AlertRuleSummary(id=rule.id, name=rule.name, rule_type=rule.rule_type) if rule else None,
    )


def alert_rule_response(session: Session, rule: AlertRule) -> AlertRuleResponse:
    agent = session.get(Agent, rule.agent_id) if rule.agent_id else None
    return AlertRuleResponse(
        id=rule.id,
        name=rule.name,
        rule_type=rule.rule_type,
        agent_id=rule.agent_id,
        enabled=rule.enabled,
        thresholds=rule.thresholds,
        window_minutes=rule.window_minutes,
        severity=rule.severity,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
        agent=_agent_summary(agent) if agent else None,
    )


def _agent_summary(agent: Agent) -> AgentSummary:
    return AgentSummary(
        id=agent.id,
        name=agent.name,
        agent_type=agent.agent_type,
        environment=agent.environment,
    )


def _run_summary(run: Run) -> RunSummary:
    return RunSummary(
        id=run.id,
        trace_id=run.trace_id,
        user_input=run.user_input,
        status=run.status,
        risk_level=run.risk_level,
        overall_score=run.overall_score,
    )
