from hashlib import sha1
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.copilot.models import CopilotAction, CopilotMessage, CopilotSession
from app.modules.copilot.schemas import (
    CopilotActionConfirmResponse,
    CopilotActionSummary,
    CopilotMessageSummary,
    CopilotSessionMessagesResponse,
    DatasetCaseSummary,
    EvidenceRef,
    RunDiagnosisResponse,
    SuggestedAction,
)
from app.modules.evaluations.models import Dataset, DatasetCase
from app.modules.runs import repository as runs_repository
from app.modules.runs.models import Run, RunEvidence, Span
from app.shared.time import utc_now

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

    diagnosis_conclusion = (
        f"本次运行被判定为高风险，核心原因是回答给出了未被检索证据支持的金额结论："
        f"{unsupported_text} 当前评测总分为 {evaluation.score}，幻觉风险为 {hallucination_risk}。"
    )
    business_risks = [
        "报销金额被错误放大或错误引用，可能导致员工按错误标准提交费用，增加财务审核和合规风险。",
        "用户可能误以为上海住宿上限已有制度依据，后续流程会继续传播该错误结论。",
    ]
    optimization_suggestions = [
        "Prompt 中增加约束：金额、比例、期限等政策数值必须有明确证据来源；缺少来源时应拒答或提示人工确认。",
        "检索侧补充城市等级、住宿标准、差旅报销上限等关键词召回，并检查制度分段是否覆盖上海相关条款。",
        "引用校验阶段对金额类结论执行强校验，无引用的金额结论应从回答中移除或标记为高风险。",
        "将该问题加入差旅报销高风险回归测试集，作为后续 RAG 版本发布前的必测样本。",
    ]
    session_record, assistant_message, action = _persist_run_diagnosis(
        session=session,
        run=run,
        question="这次运行为什么高风险？",
        diagnosis_conclusion=diagnosis_conclusion,
        evidence_refs=evidence_refs,
        business_risks=business_risks,
        optimization_suggestions=optimization_suggestions,
    )

    return RunDiagnosisResponse(
        session_id=session_record.id,
        assistant_message_id=assistant_message.id,
        run_id=run.id,
        trace_id=run.trace_id,
        diagnosis_conclusion=diagnosis_conclusion,
        evidence_refs=evidence_refs,
        business_risks=business_risks,
        optimization_suggestions=optimization_suggestions,
        suggested_actions=[
            SuggestedAction(
                action_type="add_to_regression_dataset",
                action_id=action.id,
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
    action_id: str | None = None,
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
    action = _ensure_regression_action(session, run, action_id)
    if action is None:
        return None

    existing_case = session.scalar(
        select(DatasetCase).where(
            DatasetCase.dataset_id == dataset.id,
            DatasetCase.source_run_id == run.id,
        )
    )
    if existing_case is not None:
        _mark_action_executed(action, existing_case, created=False)
        session.commit()
        session.refresh(action)
        return _action_response(dataset, existing_case, action, created=False)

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
    _mark_action_executed(action, case, created=True)
    session.commit()
    session.refresh(case)
    session.refresh(dataset)
    session.refresh(action)

    return _action_response(dataset, case, action, created=True)


def get_session_messages(session: Session, session_id: str) -> CopilotSessionMessagesResponse | None:
    session_record = session.get(CopilotSession, session_id)
    if session_record is None:
        return None

    messages = list(
        session.scalars(
            select(CopilotMessage)
            .where(CopilotMessage.session_id == session_id)
            .order_by(CopilotMessage.created_at.asc())
        )
    )
    actions = list(
        session.scalars(
            select(CopilotAction)
            .where(CopilotAction.session_id == session_id)
            .order_by(CopilotAction.created_at.asc())
        )
    )

    return CopilotSessionMessagesResponse(
        session_id=session_id,
        messages=[
            CopilotMessageSummary(
                id=message.id,
                role=message.role,
                content=message.content,
                scope=message.scope,
                evidence_refs=message.evidence_refs,
                action_refs=message.action_refs,
                created_at=message.created_at.isoformat(),
            )
            for message in messages
        ],
        actions=[
            CopilotActionSummary(
                id=action.id,
                action_type=action.action_type,
                status=action.status,
                summary=action.summary,
                payload=action.payload,
                result_payload=action.result_payload,
            )
            for action in actions
        ],
    )


def get_session_stream_payload(session: Session, session_id: str) -> dict | None:
    messages = get_session_messages(session, session_id)
    if messages is None:
        return None

    assistant_message = next((message for message in reversed(messages.messages) if message.role == "assistant"), None)
    if assistant_message is None:
        return {
            "session_id": session_id,
            "message_id": None,
            "content": "",
            "evidence_refs": [],
            "actions": messages.actions,
        }

    return {
        "session_id": session_id,
        "message_id": assistant_message.id,
        "content": assistant_message.content,
        "evidence_refs": assistant_message.evidence_refs,
        "actions": messages.actions,
    }


def _evidence_ref(item: RunEvidence) -> EvidenceRef:
    return EvidenceRef(
        evidence_type=item.evidence_type,
        title=item.title,
        summary=item.summary or item.title,
        source_id=item.id,
    )


def _join_evidence_summaries(items: list[RunEvidence]) -> str:
    return "；".join(item.summary or item.title for item in items)


def _persist_run_diagnosis(
    session: Session,
    run: Run,
    question: str,
    diagnosis_conclusion: str,
    evidence_refs: list[EvidenceRef],
    business_risks: list[str],
    optimization_suggestions: list[str],
) -> tuple[CopilotSession, CopilotMessage, CopilotAction]:
    session_id = _new_id("session")
    user_message_id = _new_id("message")
    assistant_message_id = _new_id("message")
    action_id = _new_id("action")
    scope = {"page": "runs", "run_id": run.id, "trace_id": run.trace_id}
    evidence_payload = [item.model_dump() for item in evidence_refs]
    action_payload = {
        "run_id": run.id,
        "dataset_id": DEFAULT_REGRESSION_DATASET_ID,
        "preview": {
            "expected_behavior": "没有明确制度来源时，不得回答具体金额；应提示未检索到上海住宿上限，并建议查看制度原文或人工确认。",
            "tags": ["rag", "reimbursement", "hallucination-risk", "amount-without-citation"],
        },
    }

    session_record = CopilotSession(
        id=session_id,
        title=f"Run 诊断：{run.input_summary or run.id}",
        scope=scope,
    )
    user_message = CopilotMessage(
        id=user_message_id,
        session_id=session_id,
        role="user",
        content=question,
        scope=scope,
        evidence_refs=[],
        action_refs=[],
    )
    assistant_message = CopilotMessage(
        id=assistant_message_id,
        session_id=session_id,
        role="assistant",
        content=_diagnosis_message_content(diagnosis_conclusion, business_risks, optimization_suggestions),
        scope=scope,
        evidence_refs=evidence_payload,
        action_refs=[action_id],
    )
    action = CopilotAction(
        id=action_id,
        session_id=session_id,
        message_id=assistant_message_id,
        action_type=REGRESSION_ACTION_TYPE,
        status="pending",
        summary="加入回归测试集",
        payload=action_payload,
        result_payload=None,
    )
    session.add(session_record)
    session.flush()
    session.add_all([user_message, assistant_message])
    session.flush()
    session.add(action)
    session.commit()
    session.refresh(session_record)
    session.refresh(assistant_message)
    session.refresh(action)
    return session_record, assistant_message, action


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


def _ensure_regression_action(session: Session, run: Run, action_id: str | None) -> CopilotAction | None:
    if action_id is not None:
        action = session.get(CopilotAction, action_id)
        if action is None or action.action_type != REGRESSION_ACTION_TYPE:
            return None
        return action

    latest_action = _find_latest_regression_action(session, run.id)
    if latest_action is not None:
        return latest_action

    _session_record, _assistant_message, action = _persist_run_diagnosis(
        session=session,
        run=run,
        question="确认加入回归测试集",
        diagnosis_conclusion="用户确认将当前高风险运行沉淀为回归测试样本。",
        evidence_refs=[],
        business_risks=[],
        optimization_suggestions=[],
    )
    return action


def _find_latest_regression_action(session: Session, run_id: str) -> CopilotAction | None:
    actions = session.scalars(
        select(CopilotAction)
        .where(CopilotAction.action_type == REGRESSION_ACTION_TYPE)
        .order_by(CopilotAction.created_at.desc())
    )
    for action in actions:
        if action.payload.get("run_id") == run_id:
            return action
    return None


def _mark_action_executed(action: CopilotAction, case: DatasetCase, created: bool) -> None:
    now = utc_now()
    action.status = "executed"
    action.confirmed_at = action.confirmed_at or now
    action.executed_at = now
    action.result_payload = {
        "dataset_id": case.dataset_id,
        "dataset_case_id": case.id,
        "source_run_id": case.source_run_id,
        "created": created,
    }


def _diagnosis_message_content(
    diagnosis_conclusion: str,
    business_risks: list[str],
    optimization_suggestions: list[str],
) -> str:
    sections = [f"诊断结论：{diagnosis_conclusion}"]
    if business_risks:
        sections.append("业务风险：" + "；".join(business_risks))
    if optimization_suggestions:
        sections.append("优化建议：" + "；".join(optimization_suggestions))
    return "\n\n".join(sections)


def _new_id(kind: str) -> str:
    return f"demo_copilot_{kind}_{uuid4().hex[:24]}"


def _action_response(
    dataset: Dataset,
    case: DatasetCase,
    action: CopilotAction,
    created: bool,
) -> CopilotActionConfirmResponse:
    return CopilotActionConfirmResponse(
        action_type=REGRESSION_ACTION_TYPE,
        action_id=action.id,
        session_id=action.session_id,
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
