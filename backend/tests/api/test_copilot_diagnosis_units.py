from app.db.session import SessionLocal
from app.modules.copilot.context_builder import build_run_diagnosis_context
from app.modules.copilot.model_diagnoser import (
    CopilotModelClient,
    ModelDiagnosisError,
    build_model_diagnosis_prompt_payload,
    diagnose_run_with_fake_model,
    diagnose_run_with_model_client,
)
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


def test_model_prompt_payload_preserves_run_evidence_and_output_contract() -> None:
    seed_demo_data(reset_demo=True)

    with SessionLocal() as session:
        context = build_run_diagnosis_context(session, CORE_RAG_RUN_ID)

    assert context is not None
    payload = build_model_diagnosis_prompt_payload(context)

    assert payload["task"] == "run_diagnosis"
    assert payload["output_language"] == "zh-CN"
    assert payload["run"]["run_id"] == CORE_RAG_RUN_ID
    assert "员工去上海出差" in payload["run"]["user_input"]
    assert "650 元" in payload["run"]["generation_answer"]
    assert payload["evaluation"]["overall_score"] == 62
    assert payload["evaluation"]["risk_level"] == "high"
    assert payload["evaluation"]["metrics"]["hallucination_risk"] == 88
    assert any(item["evidence_type"] == "unsupported_claim" and "650 元" in item["summary"] for item in payload["evidence"])
    assert "diagnosis_conclusion" in payload["required_output_schema"]
    assert "不得编造证据" in " ".join(payload["guardrails"])


def test_fake_model_diagnoser_uses_structured_model_client_path() -> None:
    seed_demo_data(reset_demo=True)

    with SessionLocal() as session:
        context = build_run_diagnosis_context(session, CORE_RAG_RUN_ID)

    assert context is not None
    diagnosis = diagnose_run_with_fake_model(context)

    assert "模型诊断草稿" in diagnosis.diagnosis_conclusion
    assert "高风险" in diagnosis.diagnosis_conclusion
    assert "650 元" in diagnosis.diagnosis_conclusion
    assert any(ref.evidence_type == "unsupported_claim" and "650 元" in ref.summary for ref in diagnosis.evidence_refs)
    assert any(ref.evidence_type == "evaluation_metric" and "hallucination_risk=88" in ref.summary for ref in diagnosis.evidence_refs)
    assert any("模型诊断草稿建议" in suggestion for suggestion in diagnosis.optimization_suggestions)


def test_model_diagnoser_rejects_invalid_model_result_without_forging_diagnosis() -> None:
    class BrokenModelClient(CopilotModelClient):
        def create_run_diagnosis(self, prompt_payload: dict) -> dict:
            return {
                "diagnosis_conclusion": "缺少必要字段的模型输出",
                "evidence_refs": [],
            }

    seed_demo_data(reset_demo=True)

    with SessionLocal() as session:
        context = build_run_diagnosis_context(session, CORE_RAG_RUN_ID)

    assert context is not None
    try:
        diagnose_run_with_model_client(context, BrokenModelClient())
    except ModelDiagnosisError as exc:
        assert "模型诊断输出不符合结构要求" in str(exc)
    else:
        raise AssertionError("非法模型输出不应生成诊断草稿")
