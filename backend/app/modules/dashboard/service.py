from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.agents.models import Agent
from app.modules.alerts.models import Alert
from app.modules.dashboard.schemas import (
    AgentRiskRankingItem,
    AgentSummary,
    DashboardMetrics,
    DashboardOverviewResponse,
    RecentIssueItem,
    RiskTrendItem,
)
from app.modules.runs.models import Run
from app.modules.runs.usage import usage_cost_for_run, usage_tokens_for_run
from app.shared.demo_scope import HIDDEN_RUN_SOURCES, exclude_demo_agents, exclude_demo_records, exclude_demo_runs


def dashboard_overview_response(session: Session, *, include_demo: bool = True) -> DashboardOverviewResponse:
    run_statement = select(Run).join(Agent, Agent.id == Run.agent_id)
    alert_statement = select(Alert)
    if not include_demo:
        run_statement = run_statement.where(exclude_demo_runs(Run, Agent))
        alert_statement = alert_statement.outerjoin(Agent, Agent.id == Alert.agent_id).where(
            exclude_demo_records(Alert),
            or_(Alert.agent_id.is_(None), exclude_demo_agents(Agent)),
        )
    runs = list(session.scalars(run_statement.order_by(Run.started_at.desc())))
    alerts = list(session.scalars(alert_statement.order_by(Alert.created_at.desc())))
    return DashboardOverviewResponse(
        metrics=_metrics(runs, alerts),
        risk_trends=_risk_trends(runs),
        agent_risk_ranking=_agent_risk_ranking(session, include_demo=include_demo),
        recent_issues=_recent_issues(session, runs, alerts),
    )


def _metrics(runs: list[Run], alerts: list[Alert]) -> DashboardMetrics:
    total_runs = len(runs)
    successful_runs = sum(1 for run in runs if run.status == "success")
    scored_runs = [run for run in runs if run.overall_score is not None]
    latency_values = [run.latency_ms for run in runs if run.latency_ms is not None]
    total_tokens = sum(usage_tokens_for_run(run) for run in runs)
    estimated_cost = sum((usage_cost_for_run(run) for run in runs), Decimal("0"))
    return DashboardMetrics(
        total_runs=total_runs,
        success_rate=round((successful_runs / total_runs) * 100, 2) if total_runs else 0,
        average_score=round(sum(run.overall_score or 0 for run in scored_runs) / len(scored_runs), 2)
        if scored_runs
        else None,
        high_risk_runs=sum(1 for run in runs if run.risk_level == "high"),
        open_alerts=sum(1 for alert in alerts if alert.status == "open"),
        average_latency_ms=round(sum(latency_values) / len(latency_values)) if latency_values else 0,
        total_tokens=total_tokens,
        estimated_cost=f"{estimated_cost:.6f}",
    )


def _risk_trends(runs: list[Run]) -> list[RiskTrendItem]:
    levels = ["high", "medium", "low", "unknown"]
    items: list[RiskTrendItem] = []
    for level in levels:
        grouped = [run for run in runs if (run.risk_level or "unknown") == level]
        if not grouped:
            continue
        scored = [run for run in grouped if run.overall_score is not None]
        items.append(
            RiskTrendItem(
                risk_level=level,
                run_count=len(grouped),
                average_score=round(sum(run.overall_score or 0 for run in scored) / len(scored), 2) if scored else None,
            )
        )
    return items


def _agent_risk_ranking(session: Session, *, include_demo: bool) -> list[AgentRiskRankingItem]:
    agent_statement = select(Agent)
    if not include_demo:
        has_substantive_run = (
            select(Run.id)
            .where(
                Run.agent_id == Agent.id,
                Run.source.notin_(HIDDEN_RUN_SOURCES),
                ~Run.trace_id.like("trace_probe_%"),
            )
            .exists()
        )
        agent_statement = agent_statement.where(exclude_demo_agents(Agent), has_substantive_run)
    agents = list(session.scalars(agent_statement.order_by(Agent.name.asc())))
    ranking: list[AgentRiskRankingItem] = []
    for agent in agents:
        run_statement = select(Run).where(Run.agent_id == agent.id)
        if not include_demo:
            run_statement = run_statement.where(
                Run.source.notin_(HIDDEN_RUN_SOURCES),
                ~Run.trace_id.like("trace_probe_%"),
            )
        runs = list(session.scalars(run_statement))
        scored = [run for run in runs if run.overall_score is not None]
        open_alerts = session.scalar(
            select(func.count()).select_from(Alert).where(Alert.agent_id == agent.id, Alert.status == "open")
        ) or 0
        ranking.append(
            AgentRiskRankingItem(
                agent=_agent_summary(agent),
                total_runs=len(runs),
                high_risk_runs=sum(1 for run in runs if run.risk_level == "high"),
                open_alerts=open_alerts,
                average_score=round(sum(run.overall_score or 0 for run in scored) / len(scored), 2) if scored else None,
            )
        )
    return sorted(ranking, key=lambda item: (item.high_risk_runs, item.open_alerts), reverse=True)


def _recent_issues(session: Session, runs: list[Run], alerts: list[Alert]) -> list[RecentIssueItem]:
    alert_items = [
        RecentIssueItem(
            object_type="alert",
            object_id=alert.id,
            title=alert.title,
            severity=alert.severity,
            status=alert.status,
            agent=_agent_summary(session.get(Agent, alert.agent_id)) if alert.agent_id else None,
            created_at=alert.created_at.isoformat(),
        )
        for alert in alerts[:8]
    ]
    run_items = [
        RecentIssueItem(
            object_type="run",
            object_id=run.id,
            title=run.input_summary or run.user_input,
            severity=run.risk_level or "unknown",
            status=run.status,
            agent=_agent_summary(session.get(Agent, run.agent_id)),
            created_at=run.started_at.isoformat(),
        )
        for run in runs
        if run.risk_level == "high"
    ][:8]
    return [*alert_items[:5], *run_items[:5]]


def _agent_summary(agent: Agent | None) -> AgentSummary | None:
    if agent is None:
        return None
    return AgentSummary(
        id=agent.id,
        name=agent.name,
        agent_type=agent.agent_type,
        environment=agent.environment,
    )
