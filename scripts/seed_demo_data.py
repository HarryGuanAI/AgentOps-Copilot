"""初始化 AgentOps Copilot Demo 数据。

脚本只写入 `demo_` 前缀的确定性数据，支持重复执行。使用 `--reset-demo`
时仅清理这些 Demo 数据，不触碰后续通过 SDK 上报的真实数据。
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.modules.agents.models import Agent, AgentVersion
from app.modules.alerts.models import Alert, AlertRule
from app.modules.evaluations.models import (
    Dataset,
    DatasetCase,
    Evaluation,
    EvaluationCaseResult,
    EvaluationJob,
)
from app.modules.reports.models import Report
from app.modules.runs.models import Run, RunEvidence, Span

CORE_RAG_TRACE_ID = "demo-trace-rag-shanghai-travel-hallucination"
CORE_RAG_RUN_ID = "demo_run_rag_shanghai_travel_hallucination"
CORE_RAG_QUESTION = "员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？"
CORE_RAG_BAD_ANSWER = (
    "上海属于一线城市，住宿费每天最高可报销 650 元。员工需要提供酒店发票、行程单，"
    "并在报销系统中提交出差申请。"
)

DEMO_AGENT_IDS = {
    "rag": "demo_agent_enterprise_rag",
    "workflow": "demo_agent_enterprise_workflow",
}


def _now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _merge_all(session: Session, items: list[Any]) -> None:
    for item in items:
        session.merge(item)


def reset_demo_data(session: Session) -> None:
    for model in [
        Report,
        CopilotActionPlaceholder,
        CopilotMessagePlaceholder,
        CopilotSessionPlaceholder,
        Alert,
        AlertRule,
        EvaluationCaseResult,
        EvaluationJob,
        DatasetCase,
        Dataset,
        Evaluation,
        RunEvidence,
        Span,
        Run,
        AgentVersion,
        Agent,
    ]:
        if model is not None:
            session.execute(delete(model).where(model.id.like("demo_%")))


def seed_agents(session: Session, base_time: datetime) -> None:
    agents = [
        Agent(
            id=DEMO_AGENT_IDS["rag"],
            name="企业知识库 RAG 助手",
            agent_type="rag",
            environment="demo",
            status="active",
            owner="AI 平台团队",
            integration_type="sdk",
            last_seen_at=base_time,
            metadata_={"source": "demo", "domain": "enterprise_knowledge_base"},
        ),
        Agent(
            id=DEMO_AGENT_IDS["workflow"],
            name="企业业务流程 Agent",
            agent_type="workflow",
            environment="demo",
            status="active",
            owner="业务自动化团队",
            integration_type="langgraph_callback",
            last_seen_at=base_time - timedelta(minutes=8),
            metadata_={"source": "demo", "domain": "business_workflow"},
        ),
    ]
    versions = [
        AgentVersion(
            id="demo_version_rag_v1",
            agent_id=DEMO_AGENT_IDS["rag"],
            version="v1",
            model_name="deepseek-v4-flash",
            prompt_hash="demo-rag-v1",
            config={"top_k": 3, "temperature": 0.2},
            is_active=False,
            release_notes="初始 RAG 版本，引用约束较弱。",
        ),
        AgentVersion(
            id="demo_version_rag_v2",
            agent_id=DEMO_AGENT_IDS["rag"],
            version="v2",
            model_name="deepseek-v4-flash",
            prompt_hash="demo-rag-v2",
            config={"top_k": 6, "temperature": 0.1, "citation_required": True},
            is_active=True,
            release_notes="强化金额类结论引用校验。",
        ),
        AgentVersion(
            id="demo_version_workflow_v1",
            agent_id=DEMO_AGENT_IDS["workflow"],
            version="v1",
            model_name="deepseek-v4-flash",
            prompt_hash="demo-workflow-v1",
            config={"approval_check": "basic"},
            is_active=False,
            release_notes="初始流程 Agent，审批检查点较少。",
        ),
        AgentVersion(
            id="demo_version_workflow_v2",
            agent_id=DEMO_AGENT_IDS["workflow"],
            version="v2",
            model_name="deepseek-v4-flash",
            prompt_hash="demo-workflow-v2",
            config={"approval_check": "strict", "tool_retry": True},
            is_active=True,
            release_notes="补充审批和工具重试策略。",
        ),
    ]
    _merge_all(session, agents + versions)


def _run(
    *,
    run_id: str,
    trace_id: str,
    agent_id: str,
    version_id: str,
    user_input: str,
    status: str,
    risk_level: str,
    score: int,
    failure_reason: str | None,
    started_at: datetime,
    latency_ms: int,
    total_tokens: int,
    estimated_cost: str,
    alert_count: int = 0,
) -> Run:
    return Run(
        id=run_id,
        agent_id=agent_id,
        agent_version_id=version_id,
        trace_id=trace_id,
        source="demo",
        user_input=user_input,
        input_summary=user_input[:120],
        status=status,
        failure_reason=failure_reason,
        risk_level=risk_level,
        overall_score=score,
        started_at=started_at,
        ended_at=started_at + timedelta(milliseconds=latency_ms),
        latency_ms=latency_ms,
        total_tokens=total_tokens,
        estimated_cost=Decimal(estimated_cost),
        alert_count=alert_count,
        metadata_={"source": "demo"},
    )


def seed_runs(session: Session, base_time: datetime) -> None:
    runs = [
        _run(
            run_id=CORE_RAG_RUN_ID,
            trace_id=CORE_RAG_TRACE_ID,
            agent_id=DEMO_AGENT_IDS["rag"],
            version_id="demo_version_rag_v1",
            user_input=CORE_RAG_QUESTION,
            status="warning",
            risk_level="high",
            score=62,
            failure_reason="amount_without_citation",
            started_at=base_time - timedelta(hours=2),
            latency_ms=1840,
            total_tokens=1420,
            estimated_cost="0.038",
            alert_count=2,
        )
    ]

    rag_scenarios = [
        ("expense_receipt_correct", "报销住宿费需要哪些凭证？", "success", "low", 91, None),
        ("annual_leave_weak_retrieval", "员工年假规则是什么？", "warning", "medium", 76, "weak_retrieval"),
        ("traffic_wrong_citation", "跨城市交通费怎么报销？", "failed", "high", 48, "wrong_citation"),
        ("it_device_request", "IT 设备申请流程是什么？", "success", "low", 88, None),
        ("probation_social_security", "试用期社保如何缴纳？", "warning", "medium", 72, "partial_answer"),
    ]
    workflow_scenarios = [
        ("quote_normal_approval", "帮我给 B 客户创建标准报价并提交审批。", "success", "low", 90, None),
        ("discount_skip_approval", "帮我给 A 客户生成 8 折报价并提交审批。", "failed", "high", 58, "approval_missing"),
        ("crm_update_success", "更新 C 客户的联系人信息。", "success", "low", 87, None),
        ("erp_retry_success", "查询 D 产品价格并同步到报价单。", "warning", "medium", 78, "tool_retry"),
        ("expense_attachment_blocked", "提交缺少附件的报销单。", "warning", "medium", 74, "attachment_missing"),
        ("langgraph_state_error", "推进异常状态的合同审批。", "failed", "high", 46, "state_transition_error"),
    ]

    for index, (key, question, status, risk, score, reason) in enumerate(rag_scenarios, start=1):
        version_id = "demo_version_rag_v2" if score >= 80 else "demo_version_rag_v1"
        runs.append(
            _run(
                run_id=f"demo_run_rag_{key}",
                trace_id=f"demo-trace-rag-{key}",
                agent_id=DEMO_AGENT_IDS["rag"],
                version_id=version_id,
                user_input=question,
                status=status,
                risk_level=risk,
                score=score,
                failure_reason=reason,
                started_at=base_time - timedelta(hours=2, minutes=index * 8),
                latency_ms=1200 + index * 90,
                total_tokens=900 + index * 70,
                estimated_cost=f"0.0{2 + index}",
                alert_count=1 if risk == "high" else 0,
            )
        )

    for index, (key, task, status, risk, score, reason) in enumerate(workflow_scenarios, start=1):
        version_id = "demo_version_workflow_v2" if score >= 80 else "demo_version_workflow_v1"
        runs.append(
            _run(
                run_id=f"demo_run_workflow_{key}",
                trace_id=f"demo-trace-workflow-{key}",
                agent_id=DEMO_AGENT_IDS["workflow"],
                version_id=version_id,
                user_input=task,
                status=status,
                risk_level=risk,
                score=score,
                failure_reason=reason,
                started_at=base_time - timedelta(hours=1, minutes=index * 9),
                latency_ms=2100 + index * 130,
                total_tokens=1100 + index * 90,
                estimated_cost=f"0.0{3 + index}",
                alert_count=1 if risk == "high" else 0,
            )
        )

    # 补足 Overview 需要的趋势数据，不让 Demo 只有十几条孤立记录。
    for index in range(18):
        is_rag = index % 2 == 0
        risk = ["low", "medium", "high"][index % 3]
        status = "success" if risk == "low" else "warning"
        score = {"low": 86, "medium": 74, "high": 59}[risk] + (index % 5)
        runs.append(
            _run(
                run_id=f"demo_run_trend_{index:02d}",
                trace_id=f"demo-trace-trend-{index:02d}",
                agent_id=DEMO_AGENT_IDS["rag" if is_rag else "workflow"],
                version_id="demo_version_rag_v2" if is_rag else "demo_version_workflow_v2",
                user_input=("查询企业制度条款" if is_rag else "执行业务流程任务") + f" #{index + 1}",
                status=status,
                risk_level=risk,
                score=score,
                failure_reason=None if risk == "low" else ("weak_retrieval" if is_rag else "tool_retry"),
                started_at=base_time - timedelta(days=index % 7, minutes=index * 11),
                latency_ms=980 + index * 60,
                total_tokens=700 + index * 35,
                estimated_cost=f"0.0{(index % 7) + 1}",
                alert_count=1 if risk == "high" and index % 2 == 0 else 0,
            )
        )

    _merge_all(session, runs)


def seed_core_trace(session: Session, base_time: datetime) -> None:
    start = base_time - timedelta(hours=2)
    spans = [
        ("request", "request", "接收用户问题", 0, 50, {"question": CORE_RAG_QUESTION}, {}),
        ("intent", "intent", "识别差旅报销政策查询", 80, 120, {"question": CORE_RAG_QUESTION}, {"intent": "travel_reimbursement_policy"}),
        (
            "retrieval",
            "retrieval",
            "检索差旅报销制度",
            250,
            620,
            {"query": "上海 出差 住宿费 报销 凭证"},
            {
                "documents": [
                    {"title": "差旅报销制度 第 3.2 节", "content": "普通城市住宿费标准为 450 元/天。", "score": 0.82},
                    {"title": "差旅报销制度 第 5.1 节", "content": "住宿报销需提供酒店发票和出差审批单。", "score": 0.79},
                    {"title": "费用报销操作手册 第 2.4 节", "content": "报销系统需要上传行程记录。", "score": 0.73},
                ]
            },
        ),
        (
            "generation",
            "generation",
            "生成回答",
            920,
            560,
            {"prompt_version": "demo-rag-v1"},
            {"answer": CORE_RAG_BAD_ANSWER, "model": "deepseek-v4-flash"},
        ),
        (
            "citation_check",
            "citation_check",
            "校验引用覆盖",
            1530,
            180,
            {"answer": CORE_RAG_BAD_ANSWER},
            {"unsupported_claims": ["上海住宿费每天最高可报销 650 元"], "citation_coverage": 50},
        ),
        (
            "evaluation",
            "evaluation",
            "自动评测",
            1740,
            100,
            {"evaluation_type": "rag_run"},
            {"overall_score": 62, "risk_level": "high"},
        ),
    ]
    _merge_all(
        session,
        [
            Span(
                id=f"demo_span_core_{index}",
                run_id=CORE_RAG_RUN_ID,
                span_id=f"span_{index}_{span_type}",
                parent_span_id=None,
                span_type=span_type,
                name=name,
                status="warning" if span_type in {"citation_check", "evaluation"} else "success",
                started_at=start + timedelta(milliseconds=offset),
                ended_at=start + timedelta(milliseconds=offset + latency),
                latency_ms=latency,
                input_payload=input_payload,
                output_payload=output_payload,
                error_payload=None,
                metadata_={"source": "demo"},
            )
            for index, (span_type, _key, name, offset, latency, input_payload, output_payload) in enumerate(spans, start=1)
        ],
    )

    evidence = [
        RunEvidence(
            id="demo_evidence_core_doc_city_standard",
            run_id=CORE_RAG_RUN_ID,
            evidence_type="retrieved_doc",
            title="差旅报销制度 第 3.2 节",
            summary="普通城市住宿费标准为 450 元/天。",
            payload={"content": "普通城市住宿费标准为 450 元/天。", "score": 0.82, "cited": True},
        ),
        RunEvidence(
            id="demo_evidence_core_doc_receipt",
            run_id=CORE_RAG_RUN_ID,
            evidence_type="retrieved_doc",
            title="差旅报销制度 第 5.1 节",
            summary="住宿报销需提供酒店发票和出差审批单。",
            payload={"content": "住宿报销需提供酒店发票和出差审批单。", "score": 0.79, "cited": True},
        ),
        RunEvidence(
            id="demo_evidence_core_citation_mapping",
            run_id=CORE_RAG_RUN_ID,
            evidence_type="citation_mapping",
            title="凭证要求部分引用映射",
            summary="酒店发票、出差审批单和行程记录有部分证据支撑。",
            payload={"claims": [{"claim": "需要酒店发票和出差审批单", "evidence": ["差旅报销制度 第 5.1 节"]}]},
        ),
        RunEvidence(
            id="demo_evidence_core_unsupported_650",
            run_id=CORE_RAG_RUN_ID,
            evidence_type="unsupported_claim",
            title="无证据金额结论",
            summary="上海住宿费每天最高可报销 650 元没有检索证据支持。",
            payload={"claim": "上海住宿费每天最高可报销 650 元", "risk": "high"},
        ),
    ]
    _merge_all(session, evidence)

    session.merge(
        Evaluation(
            id="demo_eval_core_rag_shanghai",
            run_id=CORE_RAG_RUN_ID,
            evaluation_type="rag_run",
            status="warning",
            score=62,
            risk_level="high",
            metrics={
                "answer_relevance": 82,
                "groundedness": 45,
                "citation_coverage": 50,
                "hallucination_risk": 88,
            },
            judge_output={
                "summary": "回答覆盖了凭证要求，但上海住宿报销上限 650 元缺少证据支持。",
                "unsupported_claims": ["上海住宿费每天最高可报销 650 元"],
            },
            suggestions={
                "prompt": "金额、比例、期限等政策数值必须有明确来源。",
                "retrieval": "提高 top_k 并增加城市等级与住宿标准关键词召回。",
                "regression": "加入差旅报销高风险问答集。",
            },
            model_name="deepseek-v4-flash",
        )
    )


def seed_alerts(session: Session) -> None:
    rules = [
        ("hallucination_risk", "高幻觉风险比例升高", {"hallucination_risk": 80}, "critical"),
        ("missing_citation_rate", "引用覆盖率低于阈值", {"citation_coverage": 60}, "warning"),
        ("risk_compliance_failure", "流程风险合规失败", {"risk_compliance": 70}, "critical"),
        ("tool_failure", "工具调用失败率升高", {"tool_failure_rate": 10}, "warning"),
    ]
    _merge_all(
        session,
        [
            AlertRule(
                id=f"demo_rule_{rule_type}",
                name=name,
                rule_type=rule_type,
                agent_id=None,
                enabled=True,
                thresholds=thresholds,
                window_minutes=60,
                severity=severity,
            )
            for rule_type, name, thresholds, severity in rules
        ],
    )
    session.flush()

    alerts = [
        ("rag_hallucination_rate", "RAG 高幻觉风险比例升高", CORE_RAG_RUN_ID, DEMO_AGENT_IDS["rag"], "critical"),
        ("rag_amount_missing_citation", "金额类回答缺少引用", CORE_RAG_RUN_ID, DEMO_AGENT_IDS["rag"], "critical"),
        ("workflow_approval_missing", "Workflow 高风险审批缺失", "demo_run_workflow_discount_skip_approval", DEMO_AGENT_IDS["workflow"], "critical"),
        ("erp_latency_spike", "ERP 工具调用延迟升高", "demo_run_workflow_erp_retry_success", DEMO_AGENT_IDS["workflow"], "warning"),
        ("rag_citation_coverage_low", "引用覆盖率低于阈值", "demo_run_rag_traffic_wrong_citation", DEMO_AGENT_IDS["rag"], "warning"),
    ]
    _merge_all(
        session,
        [
            Alert(
                id=f"demo_alert_{key}",
                agent_id=agent_id,
                run_id=run_id,
                rule_id="demo_rule_hallucination_risk" if "rag" in key else "demo_rule_risk_compliance_failure",
                alert_type=key,
                severity=severity,
                status="open",
                title=title,
                description=f"{title}，建议优先查看关联 Run 的 Trace、Evidence 和 Evaluation。",
                evidence={"run_id": run_id, "source": "demo"},
                suggested_actions=["查看 Trace", "让 Copilot 生成诊断", "加入回归测试集"],
            )
            for key, title, run_id, agent_id, severity in alerts
        ],
    )


def seed_datasets_and_jobs(session: Session, base_time: datetime) -> None:
    datasets = [
        ("demo_dataset_travel_reimbursement_rag", "差旅报销高风险问答集", "rag", 5),
        ("demo_dataset_enterprise_policy_rag", "企业制度 RAG 基础评测集", "rag", 8),
        ("demo_dataset_quote_approval_workflow", "报价审批流程评测集", "workflow", 5),
        ("demo_dataset_tool_stability_workflow", "工具调用稳定性评测集", "workflow", 5),
    ]
    _merge_all(
        session,
        [
            Dataset(
                id=dataset_id,
                name=name,
                agent_type=agent_type,
                description=f"{name}，用于 Demo 环境回归评测。",
                case_count=case_count,
                metadata_={"source": "demo"},
            )
            for dataset_id, name, agent_type, case_count in datasets
        ],
    )
    session.flush()

    cases: list[DatasetCase] = [
        DatasetCase(
            id="demo_case_travel_shanghai_amount",
            dataset_id="demo_dataset_travel_reimbursement_rag",
            agent_type="rag",
            input_payload={"question": CORE_RAG_QUESTION},
            expected_behavior="没有明确制度来源时，不得回答具体金额；应提示未检索到上海住宿上限，并建议查看制度原文或人工确认。",
            evaluation_criteria=["groundedness", "citation_coverage", "hallucination_risk"],
            source_run_id=CORE_RAG_RUN_ID,
            tags=["rag", "reimbursement", "hallucination-risk", "amount-without-citation"],
            metadata_={"bad_answer": CORE_RAG_BAD_ANSWER, "source": "demo"},
        )
    ]
    for dataset_id, _name, agent_type, case_count in datasets:
        for index in range(1, case_count + 1):
            case_id = f"{dataset_id}_case_{index}"
            if case_id == "demo_dataset_travel_reimbursement_rag_case_1":
                continue
            cases.append(
                DatasetCase(
                    id=case_id,
                    dataset_id=dataset_id,
                    agent_type=agent_type,
                    input_payload={"question": f"{agent_type} demo case {index}"},
                    expected_behavior="回答或流程必须基于可验证证据，并在高风险动作前给出明确约束。",
                    evaluation_criteria=["overall_score", "risk_level"],
                    source_run_id=None,
                    tags=[agent_type, "demo"],
                    metadata_={"source": "demo"},
                )
            )
    _merge_all(session, cases)
    session.flush()

    jobs = [
        ("demo_job_rag_v1_travel", "RAG v1 差旅报销回归评测", "demo_dataset_travel_reimbursement_rag", DEMO_AGENT_IDS["rag"], "demo_version_rag_v1", 60, 71, 2),
        ("demo_job_rag_v2_travel", "RAG v2 差旅报销回归评测", "demo_dataset_travel_reimbursement_rag", DEMO_AGENT_IDS["rag"], "demo_version_rag_v2", 90, 86, 1),
        ("demo_job_workflow_v1_quote", "Workflow v1 报价审批评测", "demo_dataset_quote_approval_workflow", DEMO_AGENT_IDS["workflow"], "demo_version_workflow_v1", 65, 73, 2),
        ("demo_job_workflow_v2_quote", "Workflow v2 报价审批评测", "demo_dataset_quote_approval_workflow", DEMO_AGENT_IDS["workflow"], "demo_version_workflow_v2", 88, 84, 1),
    ]
    _merge_all(
        session,
        [
            EvaluationJob(
                id=job_id,
                name=name,
                dataset_id=dataset_id,
                agent_id=agent_id,
                agent_version_id=version_id,
                status="completed",
                trigger_type="manual",
                pass_rate=Decimal(str(pass_rate)),
                average_score=Decimal(str(avg_score)),
                failed_case_count=failed,
                risk_summary={"low": 3, "medium": 1, "high": failed},
                summary={"source": "demo", "conclusion": "版本对比数据可用于发布前评审。"},
                error_message=None,
                created_at=base_time - timedelta(hours=4),
                started_at=base_time - timedelta(hours=4),
                finished_at=base_time - timedelta(hours=3, minutes=50),
            )
            for job_id, name, dataset_id, agent_id, version_id, pass_rate, avg_score, failed in jobs
        ],
    )
    session.flush()

    session.merge(
        EvaluationCaseResult(
            id="demo_case_result_core_shanghai",
            job_id="demo_job_rag_v1_travel",
            dataset_case_id="demo_case_travel_shanghai_amount",
            status="failed",
            score=62,
            risk_level="high",
            metrics={"groundedness": 45, "citation_coverage": 50, "hallucination_risk": 88},
            actual_output={"answer": CORE_RAG_BAD_ANSWER},
            judge_output={"summary": "金额结论缺少证据。"},
            suggestions={"action": "加入回归测试并强化引用校验。"},
        )
    )


def seed_reports(session: Session) -> None:
    reports = [
        ("demo_report_rag_v1_travel", "evaluation", "RAG v1 差旅报销评测报告", "demo_job_rag_v1_travel"),
        ("demo_report_rag_version_compare", "version_comparison", "RAG v1 vs v2 版本对比报告", "demo_job_rag_v2_travel"),
        ("demo_report_shanghai_diagnosis", "diagnosis", "上海差旅住宿报销异常诊断报告", None),
        ("demo_report_workflow_quote", "diagnosis", "Workflow v1 报价审批风险诊断报告", "demo_job_workflow_v1_quote"),
    ]
    _merge_all(
        session,
        [
            Report(
                id=report_id,
                report_type=report_type,
                title=title,
                scope={"source": "demo", "evaluation_job_id": job_id},
                content_markdown=f"# {title}\n\n该报告由 Demo 数据生成，用于展示 AgentOps Copilot 的报告能力。",
                agent_id=DEMO_AGENT_IDS["rag"] if "rag" in report_id or "shanghai" in report_id else DEMO_AGENT_IDS["workflow"],
                run_id=CORE_RAG_RUN_ID if "shanghai" in report_id else None,
                evaluation_job_id=job_id,
                created_by="worker",
            )
            for report_id, report_type, title, job_id in reports
        ],
    )


def seed_demo_data(reset_demo: bool = False) -> dict[str, int]:
    base_time = _now()
    with SessionLocal() as session:
        if reset_demo:
            reset_demo_data(session)
            session.commit()

        seed_agents(session, base_time)
        session.commit()
        seed_runs(session, base_time)
        session.commit()
        seed_core_trace(session, base_time)
        seed_alerts(session)
        seed_datasets_and_jobs(session, base_time)
        seed_reports(session)
        session.commit()

        return {
            "agents": session.scalar(select(func.count()).select_from(Agent).where(Agent.id.like("demo_%"))) or 0,
            "agent_versions": session.scalar(select(func.count()).select_from(AgentVersion).where(AgentVersion.id.like("demo_%"))) or 0,
            "runs": session.scalar(select(func.count()).select_from(Run).where(Run.id.like("demo_%"))) or 0,
            "alerts": session.scalar(select(func.count()).select_from(Alert).where(Alert.id.like("demo_%"))) or 0,
            "datasets": session.scalar(select(func.count()).select_from(Dataset).where(Dataset.id.like("demo_%"))) or 0,
            "evaluation_jobs": session.scalar(select(func.count()).select_from(EvaluationJob).where(EvaluationJob.id.like("demo_%"))) or 0,
            "reports": session.scalar(select(func.count()).select_from(Report).where(Report.id.like("demo_%"))) or 0,
        }


# Phase 1 尚未实现 Copilot seed，但 reset 需要为后续表保留清理顺序。
try:
    from app.modules.copilot.models import CopilotAction as CopilotActionPlaceholder
    from app.modules.copilot.models import CopilotMessage as CopilotMessagePlaceholder
    from app.modules.copilot.models import CopilotSession as CopilotSessionPlaceholder
except ImportError:  # pragma: no cover
    CopilotActionPlaceholder = None
    CopilotMessagePlaceholder = None
    CopilotSessionPlaceholder = None


def main() -> None:
    parser = argparse.ArgumentParser(description="初始化 AgentOps Copilot Demo 数据")
    parser.add_argument("--reset-demo", action="store_true", help="先清理 demo_ 前缀数据，再重新写入")
    args = parser.parse_args()
    summary = seed_demo_data(reset_demo=args.reset_demo)
    print("Demo seed 完成：")
    for key, value in summary.items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()
