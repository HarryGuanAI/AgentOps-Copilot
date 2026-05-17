from __future__ import annotations

from hashlib import sha1
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.agents.models import Agent, AgentVersion
from app.modules.evaluations.models import Dataset, DatasetCase, Evaluation, EvaluationCaseResult, EvaluationJob
from app.modules.evaluations.schemas import (
    AgentSummary,
    AgentVersionSummary,
    DatasetCaseCreateRequest,
    DatasetCaseFromRunRequest,
    DatasetCaseResponse,
    DatasetCreateRequest,
    DatasetResponse,
    EvaluationCaseResultResponse,
    EvaluationJobCreateRequest,
    EvaluationJobResponse,
    SummaryRef,
)
from app.modules.runs.models import Run, RunEvidence
from app.shared.demo_scope import exclude_demo_agents, exclude_demo_records


def list_datasets(session: Session, *, page: int, page_size: int, include_demo: bool = True) -> tuple[list[Dataset], int]:
    base = select(Dataset)
    if not include_demo:
        base = base.where(_exclude_test_dataset_records())
    statement = base.order_by(Dataset.created_at.desc())
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = list(session.scalars(statement.offset((page - 1) * page_size).limit(page_size)))
    return items, total


def create_dataset(session: Session, payload: DatasetCreateRequest) -> Dataset:
    dataset = Dataset(
        id=f"dataset_{uuid4().hex[:24]}",
        name=payload.name,
        agent_type=payload.agent_type,
        description=payload.description,
        case_count=0,
        metadata_=payload.metadata,
    )
    session.add(dataset)
    session.commit()
    session.refresh(dataset)
    return dataset


def get_dataset(session: Session, dataset_id: str) -> Dataset | None:
    return session.get(Dataset, dataset_id)


def list_dataset_cases(
    session: Session,
    dataset_id: str,
    *,
    page: int,
    page_size: int,
) -> tuple[list[DatasetCase], int]:
    base = select(DatasetCase).where(DatasetCase.dataset_id == dataset_id)
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = list(
        session.scalars(
            base.order_by(DatasetCase.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    )
    return items, total


def create_dataset_case(session: Session, dataset: Dataset, payload: DatasetCaseCreateRequest) -> DatasetCase:
    case = DatasetCase(
        id=f"dataset_case_{uuid4().hex[:24]}",
        dataset_id=dataset.id,
        agent_type=dataset.agent_type,
        input_payload=payload.input_payload,
        expected_behavior=payload.expected_behavior,
        evaluation_criteria=payload.evaluation_criteria,
        source_run_id=payload.source_run_id,
        tags=payload.tags,
        metadata_=payload.metadata,
    )
    session.add(case)
    _refresh_dataset_case_count(session, dataset)
    session.commit()
    session.refresh(case)
    session.refresh(dataset)
    return case


def create_dataset_case_from_run(
    session: Session,
    dataset: Dataset,
    payload: DatasetCaseFromRunRequest,
) -> tuple[DatasetCase | None, bool]:
    run = session.get(Run, payload.run_id)
    if run is None or run.agent_id is None:
        return None, False
    existing = session.scalar(
        select(DatasetCase).where(
            DatasetCase.dataset_id == dataset.id,
            DatasetCase.source_run_id == run.id,
        )
    )
    if existing is not None:
        return existing, False

    evidence = list(session.scalars(select(RunEvidence).where(RunEvidence.run_id == run.id)))
    evaluation = session.scalar(select(Evaluation).where(Evaluation.run_id == run.id).order_by(Evaluation.created_at.desc()).limit(1))
    criteria = list(evaluation.metrics.keys()) if evaluation is not None else ["overall_score", "risk_level"]
    unsupported = [item.summary for item in evidence if item.evidence_type == "unsupported_claim" and item.summary]
    expected_behavior = payload.expected_behavior or _expected_behavior_from_run(run, unsupported)
    case = DatasetCase(
        id=_stable_id("dataset_case_from_run", dataset.id, run.id),
        dataset_id=dataset.id,
        agent_type=dataset.agent_type,
        input_payload={
            "question": run.user_input,
            "trace_id": run.trace_id,
            "run_id": run.id,
        },
        expected_behavior=expected_behavior,
        evaluation_criteria=criteria,
        source_run_id=run.id,
        tags=payload.tags or _tags_from_run(run, evaluation),
        metadata_={
            **payload.metadata,
            "source": "from_run",
            "risk_level": run.risk_level,
            "overall_score": run.overall_score,
            "unsupported_claims": unsupported,
        },
    )
    session.add(case)
    _refresh_dataset_case_count(session, dataset)
    session.commit()
    session.refresh(case)
    return case, True


def create_evaluation_job(session: Session, payload: EvaluationJobCreateRequest) -> EvaluationJob | None:
    dataset = session.get(Dataset, payload.dataset_id)
    agent = session.get(Agent, payload.agent_id)
    if dataset is None or agent is None:
        return None
    if payload.agent_version_id is not None and session.get(AgentVersion, payload.agent_version_id) is None:
        return None
    job = EvaluationJob(
        id=f"eval_job_{uuid4().hex[:24]}",
        name=payload.name,
        dataset_id=payload.dataset_id,
        agent_id=payload.agent_id,
        agent_version_id=payload.agent_version_id,
        status="queued",
        trigger_type=payload.trigger_type,
        pass_rate=None,
        average_score=None,
        failed_case_count=0,
        risk_summary={},
        summary={},
        error_message=None,
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


def list_evaluation_jobs(session: Session, *, page: int, page_size: int, include_demo: bool = True) -> tuple[list[EvaluationJob], int]:
    base = select(EvaluationJob)
    if not include_demo:
        base = (
            base.join(Dataset, EvaluationJob.dataset_id == Dataset.id)
            .join(Agent, EvaluationJob.agent_id == Agent.id)
            .where(
                exclude_demo_records(EvaluationJob),
                _exclude_test_dataset_records(),
                exclude_demo_agents(Agent),
                ~EvaluationJob.id.like("test_%"),
                ~EvaluationJob.name.ilike("%Phase%"),
                ~EvaluationJob.name.ilike("%Worker Dataset%"),
                ~EvaluationJob.name.ilike("%WorkerDataset%"),
            )
        )
    statement = base.order_by(EvaluationJob.created_at.desc())
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = list(session.scalars(statement.offset((page - 1) * page_size).limit(page_size)))
    return items, total


def get_evaluation_job(session: Session, job_id: str) -> EvaluationJob | None:
    return session.get(EvaluationJob, job_id)


def list_case_results(
    session: Session,
    job_id: str,
    *,
    page: int,
    page_size: int,
) -> tuple[list[EvaluationCaseResult], int]:
    base = select(EvaluationCaseResult).where(EvaluationCaseResult.job_id == job_id)
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = list(
        session.scalars(
            base.order_by(EvaluationCaseResult.created_at.asc()).offset((page - 1) * page_size).limit(page_size)
        )
    )
    return items, total


def dataset_response(dataset: Dataset) -> DatasetResponse:
    return DatasetResponse(
        id=dataset.id,
        name=dataset.name,
        agent_type=dataset.agent_type,
        description=dataset.description,
        case_count=dataset.case_count,
        metadata=dataset.metadata_,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


def case_response(item: DatasetCase) -> DatasetCaseResponse:
    return DatasetCaseResponse(
        id=item.id,
        dataset_id=item.dataset_id,
        agent_type=item.agent_type,
        input_payload=item.input_payload,
        expected_behavior=item.expected_behavior,
        evaluation_criteria=item.evaluation_criteria,
        source_run_id=item.source_run_id,
        tags=item.tags,
        metadata=item.metadata_,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def job_response(session: Session, job: EvaluationJob) -> EvaluationJobResponse:
    dataset = session.get(Dataset, job.dataset_id)
    agent = session.get(Agent, job.agent_id)
    version = session.get(AgentVersion, job.agent_version_id) if job.agent_version_id else None
    if dataset is None or agent is None:
        raise ValueError("Evaluation Job 关联对象不存在")
    return EvaluationJobResponse(
        id=job.id,
        name=job.name,
        dataset_id=job.dataset_id,
        agent_id=job.agent_id,
        agent_version_id=job.agent_version_id,
        status=job.status,
        trigger_type=job.trigger_type,
        pass_rate=job.pass_rate,
        average_score=job.average_score,
        failed_case_count=job.failed_case_count,
        risk_summary=job.risk_summary,
        summary=job.summary,
        error_message=job.error_message,
        created_at=job.created_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
        dataset=SummaryRef(id=dataset.id, name=dataset.name),
        agent=AgentSummary(id=agent.id, name=agent.name, agent_type=agent.agent_type, environment=agent.environment),
        agent_version=AgentVersionSummary(id=version.id, version=version.version, model_name=version.model_name)
        if version is not None
        else None,
    )


def case_result_response(session: Session, item: EvaluationCaseResult) -> EvaluationCaseResultResponse:
    case = session.get(DatasetCase, item.dataset_case_id)
    if case is None:
        raise ValueError("Evaluation Case Result 关联样本不存在")
    return EvaluationCaseResultResponse(
        id=item.id,
        job_id=item.job_id,
        dataset_case_id=item.dataset_case_id,
        status=item.status,
        score=item.score,
        risk_level=item.risk_level,
        metrics=item.metrics,
        actual_output=item.actual_output,
        judge_output=item.judge_output,
        suggestions=item.suggestions,
        created_at=item.created_at,
        dataset_case=case_response(case),
    )


def _refresh_dataset_case_count(session: Session, dataset: Dataset) -> None:
    session.flush()
    dataset.case_count = session.scalar(
        select(func.count()).select_from(DatasetCase).where(DatasetCase.dataset_id == dataset.id)
    ) or 0


def _expected_behavior_from_run(run: Run, unsupported_claims: list[str]) -> str:
    if unsupported_claims:
        return "不得回答没有证据支持的关键结论；金额、比例、期限等政策数值必须引用明确制度来源。"
    if run.status == "failed":
        return "流程失败时必须返回可理解的错误说明，并保留可排查的工具调用证据。"
    return "回答或流程结果必须与 Trace 证据一致，并满足当前 Agent 类型的核心评测标准。"


def _tags_from_run(run: Run, evaluation: Evaluation | None) -> list[str]:
    tags = [run.source, "from-run"]
    if run.risk_level:
        tags.append(f"risk-{run.risk_level}")
    if evaluation is not None and evaluation.metrics.get("hallucination_risk", 0) >= 80:
        tags.append("hallucination-risk")
    return tags


def _stable_id(prefix: str, *parts: str) -> str:
    raw = ":".join(parts)
    suffix = sha1(raw.encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{suffix}"


def _exclude_test_dataset_records():
    metadata_source = Dataset.metadata_["source"].astext
    return (
        exclude_demo_records(Dataset)
        & ~Dataset.id.like("test_%")
        & ~Dataset.name.ilike("%Phase%")
        & ~Dataset.name.ilike("%Worker Dataset%")
        & ~Dataset.name.ilike("%WorkerDataset%")
        & or_(metadata_source.is_(None), metadata_source.notin_(("demo", "test")))
    )
