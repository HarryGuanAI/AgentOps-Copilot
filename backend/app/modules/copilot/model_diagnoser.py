from typing import Protocol

from app.modules.copilot.context_builder import RunDiagnosisContext
from app.modules.copilot.rule_diagnoser import RuleDiagnosisDraft, diagnose_run_with_rules


class RunDiagnoser(Protocol):
    def __call__(self, context: RunDiagnosisContext) -> RuleDiagnosisDraft: ...


def diagnose_run_with_fake_model(context: RunDiagnosisContext) -> RuleDiagnosisDraft:
    draft = diagnose_run_with_rules(context)
    return RuleDiagnosisDraft(
        diagnosis_conclusion=f"模型诊断草稿：{draft.diagnosis_conclusion}",
        evidence_refs=draft.evidence_refs,
        business_risks=draft.business_risks,
        optimization_suggestions=[
            "模型诊断草稿建议：先保持规则版证据边界，再接入真实模型生成更细粒度的修复说明。",
            *draft.optimization_suggestions,
        ],
    )
