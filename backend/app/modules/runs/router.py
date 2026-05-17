from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.runs import repository
from app.modules.runs.models import Run, Span
from app.modules.runs.schemas import (
    AgentSummary,
    AgentVersionSummary,
    EvaluationResponse,
    EvidenceResponse,
    RunDetail,
    RunListItem,
    RunListResponse,
    SpanResponse,
)

router = APIRouter(prefix="/runs", tags=["runs"])


def _agent_summary(agent) -> AgentSummary:
    return AgentSummary(
        id=agent.id,
        name=agent.name,
        agent_type=agent.agent_type,
        environment=agent.environment,
    )


def _version_summary(version) -> AgentVersionSummary | None:
    if version is None:
        return None
    return AgentVersionSummary(id=version.id, version=version.version, model_name=version.model_name)


def _run_list_item(run: Run, agent, version) -> RunListItem:
    return RunListItem(
        id=run.id,
        trace_id=run.trace_id,
        user_input=run.user_input,
        input_summary=run.input_summary,
        status=run.status,
        risk_level=run.risk_level,
        overall_score=run.overall_score,
        failure_reason=run.failure_reason,
        started_at=run.started_at,
        latency_ms=run.latency_ms,
        total_tokens=run.total_tokens,
        estimated_cost=run.estimated_cost,
        alert_count=run.alert_count,
        agent=_agent_summary(agent),
        agent_version=_version_summary(version),
    )


@router.get("", response_model=RunListResponse)
def list_runs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    agent_type: str | None = None,
    agent_id: str | None = None,
    status: str | None = None,
    risk_level: str | None = None,
    search: str | None = None,
    include_demo: bool = True,
    db: Session = Depends(get_db),
) -> RunListResponse:
    filters = repository.RunFilters(
        page=page,
        page_size=page_size,
        agent_type=agent_type,
        agent_id=agent_id,
        status=status,
        risk_level=risk_level,
        search=search,
        include_demo=include_demo,
    )
    rows, total = repository.list_runs(db, filters)
    return RunListResponse(
        items=[_run_list_item(run, agent, version) for run, agent, version in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{run_id}", response_model=RunDetail)
def get_run(run_id: str, db: Session = Depends(get_db)) -> RunDetail:
    row = repository.get_run_detail(db, run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Run 不存在")
    run, agent, version = row
    base = _run_list_item(run, agent, version)
    return RunDetail(**base.model_dump(), source=run.source, ended_at=run.ended_at, metadata=run.metadata_)


@router.get("/{run_id}/spans", response_model=list[SpanResponse])
def get_run_spans(run_id: str, db: Session = Depends(get_db)) -> list[SpanResponse]:
    _ensure_run_exists(db, run_id)
    return [_span_response(span) for span in repository.list_spans(db, run_id)]


@router.get("/{run_id}/evidence", response_model=list[EvidenceResponse])
def get_run_evidence(run_id: str, db: Session = Depends(get_db)) -> list[EvidenceResponse]:
    _ensure_run_exists(db, run_id)
    return [EvidenceResponse.model_validate(item) for item in repository.list_evidence(db, run_id)]


@router.get("/{run_id}/evaluation", response_model=EvaluationResponse)
def get_run_evaluation(run_id: str, db: Session = Depends(get_db)) -> EvaluationResponse:
    _ensure_run_exists(db, run_id)
    evaluation = repository.get_evaluation(db, run_id)
    if evaluation is None:
        raise HTTPException(status_code=404, detail="Evaluation 不存在")
    return EvaluationResponse.model_validate(evaluation)


def _ensure_run_exists(db: Session, run_id: str) -> None:
    if repository.get_run_detail(db, run_id) is None:
        raise HTTPException(status_code=404, detail="Run 不存在")


def _span_response(span: Span) -> SpanResponse:
    return SpanResponse(
        id=span.id,
        span_id=span.span_id,
        parent_span_id=span.parent_span_id,
        span_type=span.span_type,
        name=span.name,
        status=span.status,
        started_at=span.started_at,
        ended_at=span.ended_at,
        latency_ms=span.latency_ms,
        input_payload=span.input_payload,
        output_payload=span.output_payload,
        error_payload=span.error_payload,
        metadata=span.metadata_,
    )
