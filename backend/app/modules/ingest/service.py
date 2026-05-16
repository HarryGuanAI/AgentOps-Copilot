from datetime import datetime
from hashlib import sha1

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.agents.models import Agent, AgentVersion
from app.modules.ingest.schemas import (
    IngestAgentSummary,
    IngestAgentVersionSummary,
    TraceIngestRequest,
    TraceIngestResponse,
)
from app.modules.runs.models import Run, Span
from app.shared.time import utc_now


def ingest_trace(session: Session, request: TraceIngestRequest) -> TraceIngestResponse:
    agent = _upsert_agent(session, request)
    version = _upsert_agent_version(session, agent, request)
    run, created = _upsert_run(session, agent, version, request)
    _replace_spans(session, run, request)

    session.commit()
    session.refresh(agent)
    session.refresh(version)
    session.refresh(run)

    return TraceIngestResponse(
        run_id=run.id,
        trace_id=run.trace_id,
        created=created,
        span_count=len(request.spans),
        agent=IngestAgentSummary(
            id=agent.id,
            name=agent.name,
            agent_type=agent.agent_type,
            environment=agent.environment,
        ),
        agent_version=IngestAgentVersionSummary(id=version.id, version=version.version, model_name=version.model_name),
    )


def _upsert_agent(session: Session, request: TraceIngestRequest) -> Agent:
    payload = request.run
    agent = session.scalar(
        select(Agent).where(
            Agent.name == payload.agent_name,
            Agent.agent_type == payload.agent_type,
            Agent.environment == payload.environment,
        )
    )
    last_seen_at = payload.ended_at or payload.started_at
    now = utc_now()
    if agent is None:
        agent = Agent(
            id=_stable_id("ingest_agent", payload.agent_name, payload.agent_type, payload.environment),
            name=payload.agent_name,
            agent_type=payload.agent_type,
            environment=payload.environment,
            status="active",
            owner=None,
            integration_type=payload.integration_type,
            last_seen_at=last_seen_at,
            metadata_={"source": "ingest"},
        )
        session.add(agent)
        session.flush()
        return agent

    agent.status = "active"
    agent.integration_type = payload.integration_type
    agent.last_seen_at = last_seen_at
    agent.updated_at = now
    return agent


def _upsert_agent_version(session: Session, agent: Agent, request: TraceIngestRequest) -> AgentVersion:
    payload = request.run
    version = session.scalar(
        select(AgentVersion).where(
            AgentVersion.agent_id == agent.id,
            AgentVersion.version == payload.agent_version,
            AgentVersion.prompt_hash == payload.prompt_hash,
        )
    )
    if version is None:
        version = AgentVersion(
            id=_stable_id("ingest_version", agent.id, payload.agent_version, payload.prompt_hash or ""),
            agent_id=agent.id,
            version=payload.agent_version,
            model_name=payload.model_name,
            prompt_hash=payload.prompt_hash,
            config=payload.config,
            is_active=True,
            release_notes=None,
        )
        session.add(version)
        session.flush()
        return version

    version.model_name = payload.model_name
    version.config = payload.config
    version.is_active = True
    version.updated_at = utc_now()
    return version


def _upsert_run(
    session: Session,
    agent: Agent,
    version: AgentVersion,
    request: TraceIngestRequest,
) -> tuple[Run, bool]:
    payload = request.run
    run = session.scalar(select(Run).where(Run.trace_id == payload.trace_id))
    created = run is None
    if run is None:
        run = Run(
            id=_stable_id("ingest_run", payload.trace_id),
            agent_id=agent.id,
            agent_version_id=version.id,
            trace_id=payload.trace_id,
            source="sdk",
            user_input=payload.user_input,
            input_summary=payload.user_input[:120],
            status=payload.status,
            failure_reason=payload.failure_reason,
            risk_level=payload.risk_level,
            overall_score=payload.overall_score,
            started_at=payload.started_at,
            ended_at=payload.ended_at,
            latency_ms=_latency_ms(payload.started_at, payload.ended_at, payload.latency_ms),
            total_tokens=payload.total_tokens,
            estimated_cost=payload.estimated_cost,
            alert_count=0,
            metadata_=payload.metadata,
        )
        session.add(run)
        session.flush()
        return run, created

    run.agent_id = agent.id
    run.agent_version_id = version.id
    run.source = "sdk"
    run.user_input = payload.user_input
    run.input_summary = payload.user_input[:120]
    run.status = payload.status
    run.failure_reason = payload.failure_reason
    run.risk_level = payload.risk_level
    run.overall_score = payload.overall_score
    run.started_at = payload.started_at
    run.ended_at = payload.ended_at
    run.latency_ms = _latency_ms(payload.started_at, payload.ended_at, payload.latency_ms)
    run.total_tokens = payload.total_tokens
    run.estimated_cost = payload.estimated_cost
    run.metadata_ = payload.metadata
    run.updated_at = utc_now()
    return run, created


def _replace_spans(session: Session, run: Run, request: TraceIngestRequest) -> None:
    session.execute(delete(Span).where(Span.run_id == run.id))
    session.flush()
    session.add_all(
        [
            Span(
                id=_stable_id("ingest_span", run.trace_id, payload.span_id),
                run_id=run.id,
                span_id=payload.span_id,
                parent_span_id=payload.parent_span_id,
                span_type=payload.span_type,
                name=payload.name,
                status=payload.status,
                started_at=payload.started_at,
                ended_at=payload.ended_at,
                latency_ms=_latency_ms(payload.started_at, payload.ended_at, payload.latency_ms),
                input_payload=payload.input_payload,
                output_payload=payload.output_payload,
                error_payload=payload.error_payload,
                metadata_=payload.metadata,
            )
            for payload in request.spans
        ]
    )


def _latency_ms(started_at: datetime, ended_at: datetime | None, latency_ms: int | None) -> int | None:
    if latency_ms is not None:
        return latency_ms
    if ended_at is None:
        return None
    return int((ended_at - started_at).total_seconds() * 1000)


def _stable_id(prefix: str, *parts: str) -> str:
    raw = ":".join(parts)
    suffix = sha1(raw.encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{suffix}"
