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
    unsupported_text = _join_evidence_summaries(context.unsupported_claims)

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
        risk_text = _risk_text(context.risk_level)
        return RuleDiagnosisDraft(
            diagnosis_conclusion=(
                f"本次工作流运行被判定为{risk_text}，当前评测总分为 {context.evaluation_score}。"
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

    if context.risk_level == "high":
        return RuleDiagnosisDraft(
            diagnosis_conclusion=(
                "本次 RAG 运行被判定为高风险，"
                f"核心原因是回答中存在未被检索证据支持的结论：{unsupported_text or '存在关键结论缺少证据支持。'} "
                f"当前评测总分为 {context.evaluation_score}，幻觉风险为 {_metric_value(hallucination_risk)}。"
            ),
            evidence_refs=evidence_refs,
            business_risks=[
                "报销金额、关键事实、比例或流程判断如果缺少证据支撑，可能被用户当作制度依据继续使用。",
                "无证据结论会削弱知识库问答的可信度，并增加后续人工复核和合规处理成本。",
            ],
            optimization_suggestions=[
                "Prompt 中增加约束：金额、比例、期限等政策数值必须有明确证据来源；缺少来源时应拒答或提示人工确认。",
                "检索侧补充与问题相关的制度关键词和同义词，并检查知识库分段是否覆盖该业务场景。",
                "引用校验阶段对关键结论执行强校验，无引用的关键结论应从回答中移除或标记为高风险。",
                "将该问题加入高风险回归测试集，作为后续 RAG 版本发布前的必测样本。",
            ],
        )

    if context.unsupported_claims:
        return RuleDiagnosisDraft(
            diagnosis_conclusion=(
                f"本次 RAG 运行被判定为{_risk_text(context.risk_level)}，当前评测总分为 {context.evaluation_score}。"
                f"系统发现仍有结论缺少证据支持：{unsupported_text} "
                f"本次评测指标为：{_metrics_brief(context.metrics)}。"
            ),
            evidence_refs=evidence_refs,
            business_risks=[
                "当前风险未达到高风险级别，但缺少证据的结论仍可能影响用户对答案可靠性的判断。",
                "如果这类问题频繁出现，后续可能演变为引用覆盖率或幻觉风险告警。",
            ],
            optimization_suggestions=[
                "补充检索召回和引用校验，让关键结论能对应到明确文档片段。",
                "在回答生成阶段要求模型说明哪些结论来自证据，哪些内容需要人工确认。",
            ],
        )

    return RuleDiagnosisDraft(
        diagnosis_conclusion=(
            f"本次 RAG 运行被判定为{_risk_text(context.risk_level)}，当前评测总分为 {context.evaluation_score}。"
            "本次评测没有发现无证据结论；主要可继续关注检索相关性、拒答策略和回答完整度。"
            f"本次评测指标为：{_metrics_brief(context.metrics)}。"
        ),
        evidence_refs=evidence_refs,
        business_risks=[
            "当前没有发现需要立即处理的高风险结论，但检索相关性偏低时，用户可能得不到足够完整的制度答案。",
            "如果低相关检索长期存在，会降低知识库问答的覆盖率和可用性。",
        ],
        optimization_suggestions=[
            "继续补充与用户问题相关的制度文档和同义词，提升检索相关性。",
            "保留严格拒答机制：当检索证据不足时，优先提示证据不足，而不是生成没有依据的答案。",
            "观察同类问题的后续运行，如果重复出现低相关检索，再考虑加入回归评测集。",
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


def _metric_value(value: object) -> str:
    if value is None:
        return "未上报"
    return str(value)


def _risk_text(value: str) -> str:
    labels = {
        "high": "高风险",
        "medium": "中风险",
        "low": "低风险",
    }
    return labels.get(value, value)
