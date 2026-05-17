from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.agents.models import Agent, AgentVersion
from app.modules.agents.schemas import AgentHealthResponse, AgentResponse, AgentVersionResponse
from app.modules.alerts.models import Alert
from app.modules.runs.models import Run
from app.modules.runs.usage import usage_cost_for_run, usage_tokens_for_run
from app.shared.demo_scope import HIDDEN_RUN_SOURCES, exclude_demo_agents


def list_agents(session: Session, *, page: int, page_size: int, include_demo: bool = True) -> tuple[list[Agent], int]:
    base = select(Agent)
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
        base = base.where(exclude_demo_agents(Agent), has_substantive_run)
    statement = base.order_by(Agent.name.asc())
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = list(session.scalars(statement.offset((page - 1) * page_size).limit(page_size)))
    return items, total


def get_agent(session: Session, agent_id: str) -> Agent | None:
    return session.get(Agent, agent_id)


def list_agent_versions(
    session: Session,
    agent_id: str,
    *,
    page: int,
    page_size: int,
) -> tuple[list[AgentVersion], int]:
    base = select(AgentVersion).where(AgentVersion.agent_id == agent_id)
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = list(
        session.scalars(
            base.order_by(AgentVersion.is_active.desc(), AgentVersion.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return items, total


def agent_response(session: Session, agent: Agent) -> AgentResponse:
    current_version = _current_version(session, agent.id)
    return AgentResponse(
        id=agent.id,
        name=agent.name,
        agent_type=agent.agent_type,
        environment=agent.environment,
        status=agent.status,
        owner=agent.owner,
        integration_type=agent.integration_type,
        last_seen_at=agent.last_seen_at,
        metadata=agent.metadata_,
        created_at=agent.created_at,
        updated_at=agent.updated_at,
        current_version=version_response(current_version) if current_version else None,
        health=agent_health_response(session, agent.id),
    )


def version_response(version: AgentVersion) -> AgentVersionResponse:
    return AgentVersionResponse(
        id=version.id,
        agent_id=version.agent_id,
        version=version.version,
        model_name=version.model_name,
        prompt_hash=version.prompt_hash,
        config=version.config,
        is_active=version.is_active,
        release_notes=version.release_notes,
        created_at=version.created_at,
        updated_at=version.updated_at,
    )


def agent_health_response(session: Session, agent_id: str) -> AgentHealthResponse:
    runs = list(session.scalars(select(Run).where(Run.agent_id == agent_id).order_by(Run.started_at.desc())))
    total_runs = len(runs)
    successful_runs = sum(1 for run in runs if run.status == "success")
    scored_runs = [run for run in runs if run.overall_score is not None]
    latency_values = [run.latency_ms for run in runs if run.latency_ms is not None]
    total_tokens = sum(usage_tokens_for_run(run) for run in runs)
    estimated_cost = sum((usage_cost_for_run(run) for run in runs), Decimal("0"))
    open_alerts = session.scalar(
        select(func.count()).select_from(Alert).where(Alert.agent_id == agent_id, Alert.status == "open")
    ) or 0

    recent_runs = [
        {
            "id": run.id,
            "trace_id": run.trace_id,
            "user_input": run.user_input,
            "status": run.status,
            "risk_level": run.risk_level,
            "overall_score": run.overall_score,
            "started_at": run.started_at,
        }
        for run in runs[:5]
    ]
    return AgentHealthResponse(
        agent_id=agent_id,
        total_runs=total_runs,
        success_rate=round((successful_runs / total_runs) * 100, 2) if total_runs else 0,
        average_score=round(sum(run.overall_score or 0 for run in scored_runs) / len(scored_runs), 2)
        if scored_runs
        else None,
        high_risk_runs=sum(1 for run in runs if run.risk_level == "high"),
        open_alerts=open_alerts,
        average_latency_ms=round(sum(latency_values) / len(latency_values)) if latency_values else 0,
        total_tokens=total_tokens,
        estimated_cost=f"{estimated_cost:.6f}",
        recent_runs=recent_runs,
    )


def _current_version(session: Session, agent_id: str) -> AgentVersion | None:
    active = session.scalar(
        select(AgentVersion)
        .where(AgentVersion.agent_id == agent_id, AgentVersion.is_active.is_(True))
        .order_by(AgentVersion.updated_at.desc())
        .limit(1)
    )
    if active is not None:
        return active
    return session.scalar(
        select(AgentVersion)
        .where(AgentVersion.agent_id == agent_id)
        .order_by(AgentVersion.created_at.desc())
        .limit(1)
    )
