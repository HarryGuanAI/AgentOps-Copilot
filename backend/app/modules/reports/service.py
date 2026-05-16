from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.agents.models import Agent
from app.modules.evaluations.models import EvaluationJob
from app.modules.reports.models import Report
from app.modules.reports.schemas import AgentSummary, EvaluationJobSummary, ReportResponse, RunSummary
from app.modules.runs.models import Run


def list_reports(
    session: Session,
    *,
    report_type: str | None,
    page: int,
    page_size: int,
) -> tuple[list[Report], int]:
    statement = select(Report)
    if report_type:
        statement = statement.where(Report.report_type == report_type)

    total = session.scalar(select(func.count()).select_from(statement.subquery())) or 0
    items = list(
        session.scalars(statement.order_by(Report.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    )
    return items, total


def get_report(session: Session, report_id: str) -> Report | None:
    return session.get(Report, report_id)


def report_response(session: Session, report: Report) -> ReportResponse:
    agent = session.get(Agent, report.agent_id) if report.agent_id else None
    run = session.get(Run, report.run_id) if report.run_id else None
    job = session.get(EvaluationJob, report.evaluation_job_id) if report.evaluation_job_id else None
    return ReportResponse(
        id=report.id,
        report_type=report.report_type,
        title=report.title,
        scope=report.scope,
        content_markdown=report.content_markdown,
        agent_id=report.agent_id,
        run_id=report.run_id,
        evaluation_job_id=report.evaluation_job_id,
        created_by=report.created_by,
        created_at=report.created_at,
        agent=_agent_summary(agent) if agent else None,
        run=_run_summary(run) if run else None,
        evaluation_job=_job_summary(job) if job else None,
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


def _job_summary(job: EvaluationJob) -> EvaluationJobSummary:
    return EvaluationJobSummary(
        id=job.id,
        name=job.name,
        status=job.status,
        average_score=str(job.average_score) if job.average_score is not None else None,
        pass_rate=str(job.pass_rate) if job.pass_rate is not None else None,
    )
