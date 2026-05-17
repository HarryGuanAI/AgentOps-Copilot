from dataclasses import dataclass

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.modules.agents.models import Agent, AgentVersion
from app.modules.evaluations.models import Evaluation
from app.modules.runs.models import Run, RunEvidence, Span
from app.shared.demo_scope import exclude_demo_agents, exclude_demo_records


@dataclass(slots=True)
class RunFilters:
    page: int = 1
    page_size: int = 20
    agent_type: str | None = None
    agent_id: str | None = None
    status: str | None = None
    risk_level: str | None = None
    search: str | None = None
    include_demo: bool = True


def _apply_filters(statement: Select, filters: RunFilters) -> Select:
    if not filters.include_demo:
        statement = statement.where(exclude_demo_records(Run), Run.source != "demo", exclude_demo_agents(Agent))
    if filters.agent_type:
        statement = statement.where(Agent.agent_type == filters.agent_type)
    if filters.agent_id:
        statement = statement.where(Run.agent_id == filters.agent_id)
    if filters.status:
        statement = statement.where(Run.status == filters.status)
    if filters.risk_level:
        statement = statement.where(Run.risk_level == filters.risk_level)
    if filters.search:
        like_pattern = f"%{filters.search}%"
        statement = statement.where(
            Run.user_input.ilike(like_pattern) | Run.trace_id.ilike(like_pattern) | Run.failure_reason.ilike(like_pattern)
        )
    return statement


def list_runs(session: Session, filters: RunFilters) -> tuple[list[tuple[Run, Agent, AgentVersion | None]], int]:
    base = (
        select(Run, Agent, AgentVersion)
        .join(Agent, Agent.id == Run.agent_id)
        .outerjoin(AgentVersion, AgentVersion.id == Run.agent_version_id)
    )
    filtered = _apply_filters(base, filters)
    total_statement = select(func.count()).select_from(filtered.subquery())
    total = session.scalar(total_statement) or 0
    rows = session.execute(
        filtered.order_by(Run.started_at.desc())
        .offset((filters.page - 1) * filters.page_size)
        .limit(filters.page_size)
    ).all()
    return [(row[0], row[1], row[2]) for row in rows], total


def get_run_detail(session: Session, run_id: str) -> tuple[Run, Agent, AgentVersion | None] | None:
    row = session.execute(
        select(Run, Agent, AgentVersion)
        .join(Agent, Agent.id == Run.agent_id)
        .outerjoin(AgentVersion, AgentVersion.id == Run.agent_version_id)
        .where(Run.id == run_id)
    ).first()
    if row is None:
        return None
    return row[0], row[1], row[2]


def list_spans(session: Session, run_id: str) -> list[Span]:
    return list(session.scalars(select(Span).where(Span.run_id == run_id).order_by(Span.started_at.asc())))


def list_evidence(session: Session, run_id: str) -> list[RunEvidence]:
    return list(
        session.scalars(
            select(RunEvidence).where(RunEvidence.run_id == run_id).order_by(RunEvidence.evidence_type.asc(), RunEvidence.created_at.asc())
        )
    )


def get_evaluation(session: Session, run_id: str) -> Evaluation | None:
    return session.scalar(
        select(Evaluation).where(Evaluation.run_id == run_id).order_by(Evaluation.created_at.desc()).limit(1)
    )
