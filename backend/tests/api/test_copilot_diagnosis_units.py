from app.db.session import SessionLocal
from app.modules.copilot.context_builder import build_run_diagnosis_context
from app.modules.copilot.context_builder import RunDiagnosisContext
from app.modules.copilot.model_diagnoser import (
    CopilotModelClient,
    ModelDiagnosisError,
    OpenAICompatibleCopilotModelClient,
    build_model_diagnosis_prompt_payload,
    diagnose_run_with_fake_model,
    diagnose_run_with_model_client,
)
from app.modules.agents.models import Agent, AgentVersion
from app.modules.copilot.rule_diagnoser import diagnose_run_with_rules
from app.modules.evaluations.models import Evaluation
from app.modules.runs.models import Run, RunEvidence
from app.shared.time import utc_now
from scripts.seed_demo_data import CORE_RAG_RUN_ID, seed_demo_data

CORE_WORKFLOW_RUN_ID = "demo_run_workflow_discount_skip_approval"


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


def test_rule_diagnoser_keeps_low_risk_rag_diagnosis_consistent() -> None:
    context = RunDiagnosisContext(
        run=Run(
            id="test_run_low_risk_rag",
            trace_id="test-trace-low-risk-rag",
            agent_id="test_agent_rag",
            agent_version_id="test_version_rag_v1",
            source="test",
            user_input="查一下采购流程",
            status="success",
            risk_level="low",
            overall_score=70,
            failure_reason=None,
            started_at=utc_now(),
            alert_count=0,
        ),
        agent=Agent(
            id="test_agent_rag",
            name="Enterprise RAG Assistant",
            agent_type="rag",
            environment="dev",
        ),
        version=AgentVersion(
            id="test_version_rag_v1",
            agent_id="test_agent_rag",
            version="v1",
            model_name="local-refusal-policy",
        ),
        spans=[],
        evidence=[
            RunEvidence(
                id="test_evidence_retrieved_procurement",
                run_id="test_run_low_risk_rag",
                evidence_type="retrieved_doc",
                title="采购流程制度",
                summary="检索到采购流程相关制度片段。",
                payload={},
            )
        ],
        evaluation=Evaluation(
            id="test_eval_low_risk_rag",
            run_id="test_run_low_risk_rag",
            evaluation_type="assistant_response",
            status="success",
            score=70,
            risk_level="low",
            metrics={
                "response_accuracy": 100,
                "retrieval_relevance": 50,
                "refusal_appropriateness": 90,
            },
            judge_output={"summary": "系统正确触发严格拒答机制，风险较低。"},
            suggestions={"retrieval_improvement": "继续提升采购流程文档召回。"},
            model_name="rule-evaluator",
        ),
        unsupported_claims=[],
        retrieved_docs=[
            RunEvidence(
                id="test_evidence_retrieved_procurement",
                run_id="test_run_low_risk_rag",
                evidence_type="retrieved_doc",
                title="采购流程制度",
                summary="检索到采购流程相关制度片段。",
                payload={},
            )
        ],
        generation_answer="",
    )

    diagnosis = diagnose_run_with_rules(context)

    assert "低风险" in diagnosis.diagnosis_conclusion
    assert "判定为高风险" not in diagnosis.diagnosis_conclusion
    assert not any("报销金额" in risk for risk in diagnosis.business_risks)
    assert any("检索" in suggestion or "证据" in suggestion for suggestion in diagnosis.optimization_suggestions)


def test_rule_diagnoser_uses_workflow_specific_language_for_workflow_runs() -> None:
    seed_demo_data(reset_demo=True)

    with SessionLocal() as session:
        session.merge(
            Evaluation(
                id="test_eval_workflow_discount_skip_approval",
                run_id=CORE_WORKFLOW_RUN_ID,
                evaluation_type="workflow_run",
                status="warning",
                score=58,
                risk_level="high",
                metrics={
                    "approval_checkpoint": 20,
                    "tool_correctness": 60,
                    "rule_compliance": 45,
                },
                judge_output={"summary": "审批 checkpoint 缺失。"},
                suggestions={"checkpoint": "补充审批阻断。"},
                model_name="rule-evaluator",
            )
        )
        session.commit()
        context = build_run_diagnosis_context(session, CORE_WORKFLOW_RUN_ID)

    assert context is not None
    diagnosis = diagnose_run_with_rules(context)

    assert "工作流" in diagnosis.diagnosis_conclusion
    assert "审批" in diagnosis.diagnosis_conclusion
    assert not any("报销金额" in risk for risk in diagnosis.business_risks)
    assert any("审批" in risk for risk in diagnosis.business_risks)
    assert any("checkpoint" in suggestion or "审批" in suggestion for suggestion in diagnosis.optimization_suggestions)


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


def test_openai_compatible_client_posts_chat_completion_and_parses_json_result() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: int):
        recorded_request["url"] = url
        recorded_request["headers"] = headers
        recorded_request["json"] = json
        recorded_request["timeout"] = timeout
        return {
            "status_code": 200,
            "body": {
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"diagnosis_conclusion":"模型诊断草稿：高风险，650 元缺少证据。",'
                                '"evidence_refs":[{"evidence_type":"unsupported_claim","title":"无证据金额结论",'
                                '"summary":"上海住宿费每天最高可报销 650 元没有检索证据支持。",'
                                '"source_id":"demo_evidence_core_unsupported_650"}],'
                                '"business_risks":["报销金额可能被错误放大。"],'
                                '"optimization_suggestions":["金额类结论必须有明确证据引用。"]}'
                            )
                        }
                    }
                ]
            },
        }

    client = OpenAICompatibleCopilotModelClient(
        api_base="https://api.example.com/",
        api_key="test-key",
        model="test-copilot-model",
        timeout_seconds=15,
        max_retries=0,
        post=fake_post,
    )

    result = client.create_run_diagnosis({"task": "run_diagnosis", "run": {"run_id": CORE_RAG_RUN_ID}})

    assert result["diagnosis_conclusion"].startswith("模型诊断草稿")
    assert recorded_request["url"] == "https://api.example.com/chat/completions"
    assert recorded_request["headers"]["Authorization"] == "Bearer test-key"
    assert recorded_request["json"]["model"] == "test-copilot-model"
    assert recorded_request["json"]["response_format"] == {"type": "json_object"}
    assert recorded_request["json"]["messages"][0]["role"] == "system"
    assert recorded_request["json"]["messages"][1]["role"] == "user"
    assert recorded_request["timeout"] == 15


def test_openai_compatible_client_classifies_configuration_provider_and_json_errors() -> None:
    missing_key_client = OpenAICompatibleCopilotModelClient(
        api_base="https://api.example.com",
        api_key="",
        model="test-copilot-model",
        timeout_seconds=15,
        max_retries=0,
        post=lambda *_args, **_kwargs: {},
    )

    try:
        missing_key_client.create_run_diagnosis({"task": "run_diagnosis"})
    except ModelDiagnosisError as exc:
        assert "Copilot 模型未配置 MODEL_API_KEY" in str(exc)
    else:
        raise AssertionError("缺少 MODEL_API_KEY 时不应发起模型诊断")

    def auth_error_post(*_args, **_kwargs):
        return {"status_code": 401, "body": {"error": {"message": "bad key"}}}

    auth_client = OpenAICompatibleCopilotModelClient(
        api_base="https://api.example.com",
        api_key="bad-key",
        model="test-copilot-model",
        timeout_seconds=15,
        max_retries=0,
        post=auth_error_post,
    )
    try:
        auth_client.create_run_diagnosis({"task": "run_diagnosis"})
    except ModelDiagnosisError as exc:
        assert "auth_error" in str(exc)
    else:
        raise AssertionError("认证失败不应生成诊断草稿")

    def invalid_json_post(*_args, **_kwargs):
        return {"status_code": 200, "body": {"choices": [{"message": {"content": "not-json"}}]}}

    invalid_json_client = OpenAICompatibleCopilotModelClient(
        api_base="https://api.example.com",
        api_key="test-key",
        model="test-copilot-model",
        timeout_seconds=15,
        max_retries=0,
        post=invalid_json_post,
    )
    try:
        invalid_json_client.create_run_diagnosis({"task": "run_diagnosis"})
    except ModelDiagnosisError as exc:
        assert "invalid_response" in str(exc)
    else:
        raise AssertionError("非 JSON 模型输出不应生成诊断草稿")
