from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.modules.agents.models import Agent, AgentVersion
from app.modules.alerts.models import Alert
from app.modules.evaluations.models import Dataset, Evaluation, EvaluationJob
from app.modules.runs.models import Run, RunEvidence, Span
from scripts.seed_demo_data import CORE_RAG_TRACE_ID, seed_demo_data


def test_demo_seed_creates_core_demo_dataset() -> None:
    summary = seed_demo_data(reset_demo=True)

    with SessionLocal() as session:
        core_run = session.scalar(select(Run).where(Run.trace_id == CORE_RAG_TRACE_ID))

        assert summary["agents"] >= 2
        assert summary["agent_versions"] >= 4
        assert summary["runs"] >= 30
        assert summary["alerts"] >= 5
        assert summary["datasets"] >= 4
        assert summary["evaluation_jobs"] >= 4

        assert session.scalar(select(func.count()).select_from(Agent)) >= 2
        assert session.scalar(select(func.count()).select_from(AgentVersion)) >= 4
        assert session.scalar(select(func.count()).select_from(Run)) >= 30
        assert session.scalar(select(func.count()).select_from(Alert)) >= 5
        assert session.scalar(select(func.count()).select_from(Dataset)) >= 4
        assert session.scalar(select(func.count()).select_from(EvaluationJob)) >= 4

        assert core_run is not None
        assert core_run.user_input == "员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？"
        assert core_run.overall_score == 62
        assert core_run.risk_level == "high"

        span_count = session.scalar(select(func.count()).select_from(Span).where(Span.run_id == core_run.id))
        evidence_count = session.scalar(
            select(func.count()).select_from(RunEvidence).where(RunEvidence.run_id == core_run.id)
        )
        evaluation = session.scalar(select(Evaluation).where(Evaluation.run_id == core_run.id))

        assert span_count == 6
        assert evidence_count >= 3
        assert evaluation is not None
        assert evaluation.metrics["hallucination_risk"] == 88
