from dataclasses import dataclass

from app.modules.copilot.context_builder import RunDiagnosisContext
from app.modules.copilot.schemas import EvidenceRef
from app.modules.runs.models import RunEvidence


@dataclass(slots=True)
class RuleDiagnosisDraft:
    diagnosis_conclusion: str
    evidence_refs: list[EvidenceRef]
    business_risks: list[str]
    optimization_suggestions: list[str]


def diagnose_run_with_rules(context: RunDiagnosisContext) -> RuleDiagnosisDraft:
    hallucination_risk = context.metrics.get("hallucination_risk")
    unsupported_text = _join_evidence_summaries(context.unsupported_claims) or "存在关键结论缺少证据支持。"

    evidence_refs = [_evidence_ref(item) for item in context.unsupported_claims]
    evidence_refs.extend(_evidence_ref(item) for item in context.retrieved_docs[:2])
    evidence_refs.append(
        EvidenceRef(
            evidence_type="evaluation_metric",
            title="Evaluation 指标",
            summary=_evaluation_metric_summary(context),
            source_id=context.evaluation.id,
        )
    )

    if context.agent.agent_type == "workflow":
        return RuleDiagnosisDraft(
            diagnosis_conclusion=(
                f"本次工作流运行被判定为{_risk_text(context.risk_level)}，当前评测总分为 {context.evaluation_score}。"
                "核心原因通常来自流程节点、工具调用、审批 checkpoint 或规则校验结果未达到预期；"
                f"本次评测指标为：{_metrics_brief(context.metrics)}。"
            ),
            evidence_refs=evidence_refs,
            business_risks=[
                "关键审批或确认节点如果被跳过，可能导致采购、报价或合同流程在缺少人工确认的情况下继续推进。",
                "工具调用或规则校验结果不完整时，后续业务系统可能接收不准确的流程状态，增加审计和追责成本。",
            ],
            optimization_suggestions=[
                "为 workflow_node、tool_call、approval 和 checkpoint 节点补充更明确的输入、输出和状态字段，方便定位失败步骤。",
                "对关键审批 checkpoint 增加阻断规则：缺少确认、预算校验失败或规则不满足时，不应继续推进到最终提交。",
                "将该高风险流程样本加入回归评测集，后续 Agent 版本升级前复测审批路径、规则路径和异常路径。",
            ],
        )

    return RuleDiagnosisDraft(
        diagnosis_conclusion=(
            f"本次运行被判定为高风险，核心原因是回答给出了未被检索证据支持的金额结论："
            f"{unsupported_text} 当前评测总分为 {context.evaluation_score}，幻觉风险为 {hallucination_risk}。"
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
    )


def evidence_ref(item: RunEvidence) -> EvidenceRef:
    return _evidence_ref(item)


def _evidence_ref(item: RunEvidence) -> EvidenceRef:
    return EvidenceRef(
        evidence_type=item.evidence_type,
        title=item.title,
        summary=item.summary or item.title,
        source_id=item.id,
    )


def _join_evidence_summaries(items: list[RunEvidence]) -> str:
    return "；".join(item.summary or item.title for item in items)


def _evaluation_metric_summary(context: RunDiagnosisContext) -> str:
    return (
        f"overall_score={context.evaluation_score}，risk_level={context.risk_level}，"
        f"{_metrics_brief(context.metrics)}。"
    )


def _metrics_brief(metrics: dict) -> str:
    if not metrics:
        return "未上报细分指标"
    return "，".join(f"{key}={value}" for key, value in metrics.items())


def _risk_text(value: str) -> str:
    labels = {
        "high": "高风险",
        "medium": "中风险",
        "low": "低风险",
    }
    return labels.get(value, value)
