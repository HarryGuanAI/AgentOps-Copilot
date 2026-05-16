from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.modules.agents.models import Agent, AgentVersion
from app.modules.evaluations.models import Evaluation
from app.modules.runs import repository as runs_repository
from app.modules.runs.models import Run, RunEvidence, Span


@dataclass(slots=True)
class RunDiagnosisContext:
    run: Run
    agent: Agent
    version: AgentVersion | None
    spans: list[Span]
    evidence: list[RunEvidence]
    evaluation: Evaluation
    unsupported_claims: list[RunEvidence]
    retrieved_docs: list[RunEvidence]
    generation_answer: str

    @property
    def run_id(self) -> str:
        return self.run.id

    @property
    def trace_id(self) -> str:
        return self.run.trace_id

    @property
    def user_input(self) -> str:
        return self.run.user_input

    @property
    def evaluation_score(self) -> int:
        return self.evaluation.score

    @property
    def risk_level(self) -> str:
        return self.evaluation.risk_level

    @property
    def metrics(self) -> dict:
        return self.evaluation.metrics


def build_run_diagnosis_context(session: Session, run_id: str) -> RunDiagnosisContext | None:
    run_row = runs_repository.get_run_detail(session, run_id)
    if run_row is None:
        return None

    run, agent, version = run_row
    evaluation = runs_repository.get_evaluation(session, run_id)
    if evaluation is None:
        return None

    spans = runs_repository.list_spans(session, run_id)
    evidence = runs_repository.list_evidence(session, run_id)
    return RunDiagnosisContext(
        run=run,
        agent=agent,
        version=version,
        spans=spans,
        evidence=evidence,
        evaluation=evaluation,
        unsupported_claims=[item for item in evidence if item.evidence_type == "unsupported_claim"],
        retrieved_docs=[item for item in evidence if item.evidence_type == "retrieved_doc"],
        generation_answer=_extract_generation_answer(spans),
    )


def _extract_generation_answer(spans: list[Span]) -> str:
    for span in spans:
        if span.span_type == "generation":
            answer = span.output_payload.get("answer")
            if isinstance(answer, str):
                return answer
    return ""
