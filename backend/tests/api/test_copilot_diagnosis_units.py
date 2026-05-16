from app.db.session import SessionLocal
from app.modules.copilot.context_builder import build_run_diagnosis_context
from app.modules.copilot.rule_diagnoser import diagnose_run_with_rules
from scripts.seed_demo_data import CORE_RAG_RUN_ID, seed_demo_data


def test_context_builder_collects_run_evidence_evaluation_and_generation_answer() -> None:
    seed_demo_data(reset_demo=True)

    with SessionLocal() as session:
        context = build_run_diagnosis_context(session, CORE_RAG_RUN_ID)

    assert context is not None
    assert context.run_id == CORE_RAG_RUN_ID
    assert context.trace_id == "demo-trace-rag-shanghai-travel-hallucination"
    assert "员工去上海出差" in context.user_input
    assert context.evaluation_score == 62
    assert context.risk_level == "high"
    assert context.metrics["hallucination_risk"] == 88
    assert len(context.unsupported_claims) == 1
    assert "650 元" in context.unsupported_claims[0].summary
    assert len(context.retrieved_docs) >= 2
    assert "650 元" in context.generation_answer


def test_rule_diagnoser_builds_structured_diagnosis_from_context() -> None:
    seed_demo_data(reset_demo=True)

    with SessionLocal() as session:
        context = build_run_diagnosis_context(session, CORE_RAG_RUN_ID)

    assert context is not None
    diagnosis = diagnose_run_with_rules(context)

    assert "高风险" in diagnosis.diagnosis_conclusion
    assert "650 元" in diagnosis.diagnosis_conclusion
    assert any(ref.evidence_type == "unsupported_claim" and "650 元" in ref.summary for ref in diagnosis.evidence_refs)
    assert any(ref.evidence_type == "evaluation_metric" and "hallucination_risk=88" in ref.summary for ref in diagnosis.evidence_refs)
    assert any("报销金额" in risk for risk in diagnosis.business_risks)
    assert any("引用校验" in suggestion for suggestion in diagnosis.optimization_suggestions)
