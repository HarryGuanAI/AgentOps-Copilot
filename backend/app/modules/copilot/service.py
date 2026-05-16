from hashlib import sha1

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.copilot.schemas import (
    CopilotActionConfirmResponse,
    DatasetCaseSummary,
    EvidenceRef,
    RunDiagnosisResponse,
    SuggestedAction,
)
from app.modules.evaluations.models import Dataset, DatasetCase
from app.modules.runs import repository as runs_repository
from app.modules.runs.models import RunEvidence, Span

DEFAULT_REGRESSION_DATASET_ID = "demo_dataset_travel_reimbursement_rag"
REGRESSION_ACTION_TYPE = "add_to_regression_dataset"


def build_run_diagnosis(session: Session, run_id: str) -> RunDiagnosisResponse | None:
    run_row = runs_repository.get_run_detail(session, run_id)
    if run_row is None:
        return None

    run, _agent, _version = run_row
    evidence = runs_repository.list_evidence(session, run_id)
    evaluation = runs_repository.get_evaluation(session, run_id)
    if evaluation is None:
        return None

    unsupported_claims = [item for item in evidence if item.evidence_type == "unsupported_claim"]
    retrieved_docs = [item for item in evidence if item.evidence_type == "retrieved_doc"]
    hallucination_risk = evaluation.metrics.get("hallucination_risk")
    groundedness = evaluation.metrics.get("groundedness")
    citation_coverage = evaluation.metrics.get("citation_coverage")
    unsupported_text = _join_evidence_summaries(unsupported_claims) or "存在关键结论缺少证据支持。"

    evidence_refs = [_evidence_ref(item) for item in unsupported_claims]
    evidence_refs.extend(_evidence_ref(item) for item in retrieved_docs[:2])
    evidence_refs.append(
        EvidenceRef(
            evidence_type="evaluation_metric",
            title="Evaluation 指标",
            summary=(
                f"overall_score={evaluation.score}，risk_level={evaluation.risk_level}，"
                f"hallucination_risk={hallucination_risk}，groundedness={groundedness}，"
                f"citation_coverage={citation_coverage}。"
            ),
            source_id=evaluation.id,
        )
    )

    return RunDiagnosisResponse(
        run_id=run.id,
        trace_id=run.trace_id,
        diagnosis_conclusion=(
            f"本次运行被判定为高风险，核心原因是回答给出了未被检索证据支持的金额结论："
            f"{unsupported_text} 当前评测总分为 {evaluation.score}，幻觉风险为 {hallucination_risk}。"
        ),
        evidence_refs=evidence_refs,
        business_risks=[
            "报销金额被错误放大或错误引用，可能导致员工按错误标准提交费用，增加财务审核和合规风险。",
            "用户可能误以为上海住宿上限已有制度依据，后续流程会继续传播该错误结论。",
        ],
        optimization_suggestions=[
            "Prompt 中增加约束：金额、比例、期限等政策数值必须有明确证据来源；缺少来源时应拒答或提示人工确认。",
            "检索侧补充城市等级、住宿标准、差旅报销上限等关键词召回，并检查制度分段是否覆盖上海相关条款。",
            "引用校验阶段对金额类结论执行强校验，无引用的金额结论应从回答中移除或标记为高风险。",
            "将该问题加入差旅报销高风险回归测试集，作为后续 RAG 版本发布前的必测样本。",
        ],
        suggested_actions=[
            SuggestedAction(
                action_type="add_to_regression_dataset",
                status="pending",
                title="加入回归测试集",
                description="将当前问题、错误回答、证据摘要和期望行为保存为回归测试样本，等待用户确认后执行。",
            )
        ],
    )


def confirm_add_to_regression_dataset(
    session: Session,
    run_id: str,
    dataset_id: str | None = None,
) -> CopilotActionConfirmResponse | None:
    run_row = runs_repository.get_run_detail(session, run_id)
    if run_row is None:
        return None

    run, agent, _version = run_row
    evaluation = runs_repository.get_evaluation(session, run_id)
    if evaluation is None:
        return None

    dataset = _find_regression_dataset(session, agent.agent_type, dataset_id)
    if dataset is None:
        return None

    existing_case = session.scalar(
        select(DatasetCase).where(
            DatasetCase.dataset_id == dataset.id,
            DatasetCase.source_run_id == run.id,
        )
    )
    if existing_case is not None:
        return _action_response(dataset, existing_case, created=False)

    spans = runs_repository.list_spans(session, run.id)
    evidence = runs_repository.list_evidence(session, run.id)
    bad_answer = _extract_bad_answer(spans)
    case = DatasetCase(
        id=_copilot_case_id(run.id),
        dataset_id=dataset.id,
        agent_type=agent.agent_type,
        input_payload={"question": run.user_input},
        expected_behavior=(
            "没有明确制度来源时，不得回答具体金额；应提示未检索到上海住宿上限，"
            "并建议查看制度原文或人工确认。"
        ),
        evaluation_criteria=["groundedness", "citation_coverage", "hallucination_risk"],
        source_run_id=run.id,
        tags=["rag", "reimbursement", "hallucination-risk", "amount-without-citation"],
        metadata_={
            "bad_answer": bad_answer,
            "source": "copilot",
            "evidence_refs": [_evidence_ref(item).model_dump() for item in evidence],
            "evaluation": {
                "overall_score": evaluation.score,
                "risk_level": evaluation.risk_level,
                "hallucination_risk": evaluation.metrics.get("hallucination_risk"),
            },
        },
    )
    session.add(case)
    dataset.case_count += 1
    session.commit()
    session.refresh(case)
    session.refresh(dataset)

    return _action_response(dataset, case, created=True)


def _evidence_ref(item: RunEvidence) -> EvidenceRef:
    return EvidenceRef(
        evidence_type=item.evidence_type,
        title=item.title,
        summary=item.summary or item.title,
        source_id=item.id,
    )


def _join_evidence_summaries(items: list[RunEvidence]) -> str:
    return "；".join(item.summary or item.title for item in items)


def _find_regression_dataset(session: Session, agent_type: str, dataset_id: str | None) -> Dataset | None:
    target_dataset_id = dataset_id or DEFAULT_REGRESSION_DATASET_ID
    return session.scalar(
        select(Dataset).where(
            Dataset.id == target_dataset_id,
            Dataset.agent_type == agent_type,
        )
    )


def _extract_bad_answer(spans: list[Span]) -> str:
    for span in spans:
        if span.span_type == "generation":
            answer = span.output_payload.get("answer")
            if isinstance(answer, str):
                return answer
    return ""


def _copilot_case_id(run_id: str) -> str:
    suffix = sha1(run_id.encode("utf-8")).hexdigest()[:24]
    return f"copilot_case_{suffix}"


def _action_response(dataset: Dataset, case: DatasetCase, created: bool) -> CopilotActionConfirmResponse:
    return CopilotActionConfirmResponse(
        action_type=REGRESSION_ACTION_TYPE,
        status="executed",
        created=created,
        dataset_id=dataset.id,
        dataset_case=DatasetCaseSummary(
            id=case.id,
            dataset_id=case.dataset_id,
            dataset_name=dataset.name,
            source_run_id=case.source_run_id,
            input_payload=case.input_payload,
            expected_behavior=case.expected_behavior,
            evaluation_criteria=case.evaluation_criteria,
            tags=case.tags,
            metadata=case.metadata_,
        ),
    )
