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
    groundedness = context.metrics.get("groundedness")
    citation_coverage = context.metrics.get("citation_coverage")
    unsupported_text = _join_evidence_summaries(context.unsupported_claims) or "存在关键结论缺少证据支持。"

    evidence_refs = [_evidence_ref(item) for item in context.unsupported_claims]
    evidence_refs.extend(_evidence_ref(item) for item in context.retrieved_docs[:2])
    evidence_refs.append(
        EvidenceRef(
            evidence_type="evaluation_metric",
            title="Evaluation 指标",
            summary=(
                f"overall_score={context.evaluation_score}，risk_level={context.risk_level}，"
                f"hallucination_risk={hallucination_risk}，groundedness={groundedness}，"
                f"citation_coverage={citation_coverage}。"
            ),
            source_id=context.evaluation.id,
        )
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
