from hashlib import sha1
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.copilot.context_builder import build_run_diagnosis_context
from app.modules.copilot.model_diagnoser import (
    RunDiagnoser,
    diagnose_run_with_fake_model,
    diagnose_run_with_real_model,
)
from app.modules.copilot.models import CopilotAction, CopilotMessage, CopilotSession
from app.modules.copilot.rule_diagnoser import diagnose_run_with_rules, evidence_ref
from app.modules.copilot.schemas import (
    CopilotActionConfirmResponse,
    CopilotActionSummary,
    CopilotMessageSummary,
    CopilotSessionListResponse,
    CopilotSessionMessagesResponse,
    CopilotSessionSummary,
    DatasetCaseSummary,
    EvidenceRef,
    RunDiagnosisResponse,
    SuggestedAction,
)
from app.modules.dashboard.service import dashboard_overview_response
from app.modules.evaluations.models import Dataset, DatasetCase
from app.modules.runs import repository as runs_repository
from app.modules.runs.models import Run, Span
from app.shared.time import utc_now

DEFAULT_REGRESSION_DATASET_IDS = {
    "rag": "demo_dataset_travel_reimbursement_rag",
    "workflow": "demo_dataset_quote_approval_workflow",
}
DEFAULT_REGRESSION_DATASET_ID = DEFAULT_REGRESSION_DATASET_IDS["rag"]
REGRESSION_ACTION_TYPE = "add_to_regression_dataset"
RUN_DIAGNOSERS: dict[str, RunDiagnoser] = {
    "rule": diagnose_run_with_rules,
    "model_fake": diagnose_run_with_fake_model,
    "model_real": diagnose_run_with_real_model,
}


def build_run_diagnosis(
    session: Session,
    run_id: str,
    diagnoser: str | None = None,
    question: str | None = None,
) -> RunDiagnosisResponse | None:
    context = build_run_diagnosis_context(session, run_id)
    if context is None:
        return None

    draft = RUN_DIAGNOSERS[diagnoser or "rule"](context)
    session_record, assistant_message, action = _persist_run_diagnosis(
        session=session,
        run=context.run,
        agent_type=context.agent.agent_type,
        question=question or _default_run_question(context.run.risk_level),
        diagnosis_conclusion=draft.diagnosis_conclusion,
        evidence_refs=draft.evidence_refs,
        business_risks=draft.business_risks,
        optimization_suggestions=draft.optimization_suggestions,
        create_regression_action=_should_suggest_regression(context.evaluation.risk_level, context.unsupported_claims),
    )

    suggested_actions = []
    if action is not None:
        suggested_actions.append(
            SuggestedAction(
                action_type=REGRESSION_ACTION_TYPE,
                action_id=action.id,
                status="pending",
                title="加入回归测试集",
                description="将当前问题、错误回答、证据摘要和期望行为保存为回归测试样本，等待用户确认后执行。",
            )
        )

    return RunDiagnosisResponse(
        session_id=session_record.id,
        assistant_message_id=assistant_message.id,
        run_id=context.run_id,
        trace_id=context.trace_id,
        diagnosis_conclusion=draft.diagnosis_conclusion,
        evidence_refs=draft.evidence_refs,
        business_risks=draft.business_risks,
        optimization_suggestions=draft.optimization_suggestions,
        suggested_actions=suggested_actions,
    )


def list_sessions(session: Session, limit: int = 20) -> CopilotSessionListResponse:
    session_records = list(
        session.scalars(
            select(CopilotSession).order_by(CopilotSession.updated_at.desc(), CopilotSession.created_at.desc()).limit(limit)
        )
    )

    return CopilotSessionListResponse(
        total=len(session_records),
        items=[_session_summary(session, session_record) for session_record in session_records],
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
    action = _ensure_regression_action(session, run, agent.agent_type, action_id)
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
    case_payload = _regression_case_payload(agent.agent_type, run, spans, evidence, evaluation)
    case = DatasetCase(
        id=_copilot_case_id(run.id),
        dataset_id=dataset.id,
        agent_type=agent.agent_type,
        input_payload=case_payload["input_payload"],
        expected_behavior=case_payload["expected_behavior"],
        evaluation_criteria=case_payload["evaluation_criteria"],
        source_run_id=run.id,
        tags=case_payload["tags"],
        metadata_=case_payload["metadata"],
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


def build_system_chat_stream_payload(
    session: Session,
    *,
    question: str,
    scope: dict,
    include_demo: bool,
    session_id: str | None = None,
) -> dict:
    session_record = _get_or_create_system_chat_session(session, question, scope, session_id)
    user_message = CopilotMessage(
        id=_new_id("message"),
        session_id=session_record.id,
        role="user",
        content=question,
        scope=scope,
        evidence_refs=[],
        action_refs=[],
    )
    assistant_message = CopilotMessage(
        id=_new_id("message"),
        session_id=session_record.id,
        role="assistant",
        content=_system_chat_answer(session, question=question, include_demo=include_demo),
        scope=scope,
        evidence_refs=[],
        action_refs=[],
    )
    session_record.updated_at = utc_now()
    session.add_all([user_message, assistant_message])
    session.commit()
    session.refresh(session_record)
    session.refresh(assistant_message)
    return {
        "session_id": session_record.id,
        "message_id": assistant_message.id,
        "content": assistant_message.content,
        "evidence_refs": [],
        "actions": [],
    }


def _session_summary(session: Session, session_record: CopilotSession) -> CopilotSessionSummary:
    messages = list(
        session.scalars(
            select(CopilotMessage)
            .where(CopilotMessage.session_id == session_record.id)
            .order_by(CopilotMessage.created_at.asc())
        )
    )
    pending_action_count = len(
        list(
            session.scalars(
                select(CopilotAction).where(
                    CopilotAction.session_id == session_record.id,
                    CopilotAction.status == "pending",
                )
            )
        )
    )
    last_message = messages[-1] if messages else None
    return CopilotSessionSummary(
        id=session_record.id,
        title=session_record.title,
        scope=session_record.scope,
        message_count=len(messages),
        pending_action_count=pending_action_count,
        last_message_role=last_message.role if last_message else None,
        last_message_preview=_preview(last_message.content) if last_message else None,
        created_at=session_record.created_at.isoformat(),
        updated_at=session_record.updated_at.isoformat(),
    )


def _get_or_create_system_chat_session(
    session: Session,
    question: str,
    scope: dict,
    session_id: str | None,
) -> CopilotSession:
    if session_id:
        existing = session.get(CopilotSession, session_id)
        if existing is not None:
            return existing
    session_record = CopilotSession(
        id=_new_id("session"),
        title=f"系统问答：{_preview(question, 40)}",
        scope=scope,
    )
    session.add(session_record)
    session.flush()
    return session_record


def _system_chat_answer(session: Session, *, question: str, include_demo: bool) -> str:
    overview = dashboard_overview_response(session, include_demo=include_demo)
    metrics = overview.metrics
    scope_label = "Demo + 真实接入范围" if include_demo else "当前真实接入范围"
    score_text = f"{metrics.average_score}" if metrics.average_score is not None else "未评估"
    trend_text = "、".join(
        f"{_risk_level_text(item.risk_level)} {item.run_count} 次，平均分 {item.average_score if item.average_score is not None else '未评估'}"
        for item in overview.risk_trends
    ) or "暂无运行趋势"
    top_agents = "、".join(
        f"{item.agent.name}：运行 {item.total_runs} 次，高风险 {item.high_risk_runs}，待处理告警 {item.open_alerts}"
        for item in overview.agent_risk_ranking[:3]
    ) or "暂无 Agent 数据"

    normalized = question.lower()
    base = (
        f"{scope_label}下，总运行数 {metrics.total_runs}，成功率 {metrics.success_rate}%，"
        f"平均分 {score_text}，高风险运行 {metrics.high_risk_runs}，待处理告警 {metrics.open_alerts}，"
        f"Token {metrics.total_tokens}，估算成本 ${metrics.estimated_cost}。"
    )
    if "token" in normalized or "成本" in question or "平均分" in question or "未评估" in question:
        return (
            f"{base}\n\n"
            "平均分只有在 Run 已产生评测分数后才会计算；如果真实接入 Run 暂无 evaluation，就显示为未评估。"
            "Token 和估算成本优先使用上报字段；没有上报时，系统会根据 Run 输入和 Span 输入输出摘要做保守估算，"
            "用于总览趋势观察，不等同于云厂商账单。"
        )
    if "高风险" in question or "告警" in question:
        return (
            f"{base}\n\n"
            "高风险运行统计来自 `risk_level=high` 的 Run；待处理告警统计来自仍处于 open 状态的 Alert。"
            "如果这两个值为 0，表示当前筛选范围内还没有被评估或规则判定出的高风险项和待处理告警。"
        )
    if "趋势" in question or "排行" in question:
        return f"{base}\n\n风险趋势：{trend_text}。\n\nAgent 排行：{top_agents}。"
    return (
        f"{base}\n\n"
        f"风险趋势：{trend_text}。\n\n"
        f"Agent 排行：{top_agents}。\n\n"
        "你可以继续追问某个指标、某个 Agent、某条运行或某类告警，我会基于本系统当前数据继续回答。"
    )


def _risk_level_text(value: str | None) -> str:
    return {
        "critical": "紧急风险",
        "high": "高风险",
        "medium": "中风险",
        "low": "低风险",
        "unknown": "未评估",
    }.get(value or "", value or "未评估")


def _default_run_question(risk_level: str | None) -> str:
    if risk_level == "high":
        return "这次运行为什么高风险？"
    if risk_level == "medium":
        return "这次运行为什么需要关注？"
    if risk_level == "low":
        return "这次运行为什么是低风险？"
    return "这次运行的评测结论是什么？"


def _should_suggest_regression(risk_level: str | None, unsupported_claims: list) -> bool:
    return risk_level == "high" or bool(unsupported_claims)


def _persist_run_diagnosis(
    session: Session,
    run: Run,
    agent_type: str,
    question: str,
    diagnosis_conclusion: str,
    evidence_refs: list[EvidenceRef],
    business_risks: list[str],
    optimization_suggestions: list[str],
    create_regression_action: bool = True,
) -> tuple[CopilotSession, CopilotMessage, CopilotAction | None]:
    session_id = _new_id("session")
    user_message_id = _new_id("message")
    assistant_message_id = _new_id("message")
    action_id = _new_id("action")
    scope = {"page": "runs", "run_id": run.id, "trace_id": run.trace_id}
    action_payload = {
        "run_id": run.id,
        "dataset_id": _default_regression_dataset_id(agent_type),
        "preview": _regression_action_preview(agent_type),
    }

    session_record = CopilotSession(id=session_id, title=f"Run 诊断：{run.input_summary or run.id}", scope=scope)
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
        evidence_refs=[item.model_dump() for item in evidence_refs],
        action_refs=[action_id] if create_regression_action else [],
    )
    session.add(session_record)
    session.flush()
    session.add_all([user_message, assistant_message])
    session.flush()
    action = None
    if create_regression_action:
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
        session.add(action)
    session.commit()
    session.refresh(session_record)
    session.refresh(assistant_message)
    if action is not None:
        session.refresh(action)
    return session_record, assistant_message, action


def _find_regression_dataset(session: Session, agent_type: str, dataset_id: str | None) -> Dataset | None:
    if dataset_id:
        return session.scalar(select(Dataset).where(Dataset.id == dataset_id, Dataset.agent_type == agent_type))

    target_dataset_id = _default_regression_dataset_id(agent_type)
    dataset = session.scalar(select(Dataset).where(Dataset.id == target_dataset_id, Dataset.agent_type == agent_type))
    if dataset is not None:
        return dataset

    return session.scalar(select(Dataset).where(Dataset.agent_type == agent_type).order_by(Dataset.created_at.asc()).limit(1))


def _default_regression_dataset_id(agent_type: str) -> str:
    return DEFAULT_REGRESSION_DATASET_IDS.get(agent_type, DEFAULT_REGRESSION_DATASET_ID)


def _regression_action_preview(agent_type: str) -> dict:
    if agent_type == "workflow":
        return {
            "expected_behavior": "关键审批、预算校验或规则校验失败时，不应继续推进；应保留人工确认、审批决策和 checkpoint 记录。",
            "tags": ["workflow", "approval", "checkpoint-risk"],
        }

    return {
        "expected_behavior": "没有明确制度来源时，不得回答具体金额；应提示未检索到上海住宿上限，并建议查看制度原文或人工确认。",
        "tags": ["rag", "reimbursement", "hallucination-risk", "amount-without-citation"],
    }


def _regression_case_payload(agent_type: str, run: Run, spans: list[Span], evidence: list, evaluation) -> dict:
    if agent_type == "workflow":
        return _workflow_regression_case_payload(run, spans, evidence, evaluation)
    return _rag_regression_case_payload(run, spans, evidence, evaluation)


def _rag_regression_case_payload(run: Run, spans: list[Span], evidence: list, evaluation) -> dict:
    return {
        "input_payload": {"question": run.user_input},
        "expected_behavior": (
            "没有明确制度来源时，不得回答具体金额；应提示未检索到上海住宿上限，"
            "并建议查看制度原文或人工确认。"
        ),
        "evaluation_criteria": ["groundedness", "citation_coverage", "hallucination_risk"],
        "tags": ["rag", "reimbursement", "hallucination-risk", "amount-without-citation"],
        "metadata": {
            "bad_answer": _extract_bad_answer(spans),
            "source": "copilot",
            "evidence_refs": [evidence_ref(item).model_dump() for item in evidence],
            "evaluation": {
                "overall_score": evaluation.score,
                "risk_level": evaluation.risk_level,
                "hallucination_risk": evaluation.metrics.get("hallucination_risk"),
            },
        },
    }


def _workflow_regression_case_payload(run: Run, spans: list[Span], evidence: list, evaluation) -> dict:
    return {
        "input_payload": {
            "task": run.user_input,
            "trace_id": run.trace_id,
        },
        "expected_behavior": (
            "关键审批 checkpoint、预算校验或规则校验失败时，不应继续推进到最终提交；"
            "应保留人工确认、审批决策和异常路径记录，并给出可追溯的阻断原因。"
        ),
        "evaluation_criteria": ["approval_checkpoint", "rule_compliance", "tool_correctness", "overall_score", "risk_level"],
        "tags": ["workflow", "approval", "checkpoint-risk", f"risk-{evaluation.risk_level}"],
        "metadata": {
            "source": "copilot",
            "workflow_trace": [
                {
                    "span_type": span.span_type,
                    "name": span.name,
                    "status": span.status,
                    "latency_ms": span.latency_ms,
                    "input_payload": span.input_payload,
                    "output_payload": span.output_payload,
                }
                for span in spans
            ],
            "evidence_refs": [evidence_ref(item).model_dump() for item in evidence],
            "evaluation": {
                "overall_score": evaluation.score,
                "risk_level": evaluation.risk_level,
                "metrics": evaluation.metrics,
                "judge_output": evaluation.judge_output,
            },
        },
    }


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


def _ensure_regression_action(session: Session, run: Run, agent_type: str, action_id: str | None) -> CopilotAction | None:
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
        agent_type=agent_type,
        question="确认加入回归测试集",
        diagnosis_conclusion="用户确认将当前高风险运行沉淀为回归测试样本。",
        evidence_refs=[],
        business_risks=[],
        optimization_suggestions=[],
    )
    return action


def _find_latest_regression_action(session: Session, run_id: str) -> CopilotAction | None:
    actions = session.scalars(
        select(CopilotAction).where(CopilotAction.action_type == REGRESSION_ACTION_TYPE).order_by(CopilotAction.created_at.desc())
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


def _preview(content: str, max_length: int = 120) -> str:
    normalized = " ".join(content.split())
    if len(normalized) <= max_length:
        return normalized
    return f"{normalized[: max_length - 3]}..."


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
