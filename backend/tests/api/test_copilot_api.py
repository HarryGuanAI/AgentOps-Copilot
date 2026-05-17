import json

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from uuid import uuid4

from app.db.session import SessionLocal
from app.main import app
from app.modules.copilot import model_diagnoser
from app.modules.copilot.models import CopilotAction, CopilotMessage, CopilotSession
from app.modules.evaluations.models import Dataset, DatasetCase, Evaluation
from scripts.seed_demo_data import CORE_RAG_RUN_ID, seed_demo_data

CORE_WORKFLOW_RUN_ID = "demo_run_workflow_discount_skip_approval"


def _stream_delta_text(body: str) -> str:
    chunks: list[str] = []
    for line in body.splitlines():
        if not line.startswith("data: "):
            continue

        payload = json.loads(line.removeprefix("data: "))
        if isinstance(payload, dict) and isinstance(payload.get("delta"), str):
            chunks.append(payload["delta"])
    return "".join(chunks)


def test_run_diagnosis_returns_evidence_grounded_static_diagnosis() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post("/api/v1/copilot/run-diagnosis", json={"run_id": CORE_RAG_RUN_ID})

    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == CORE_RAG_RUN_ID
    assert data["session_id"].startswith("demo_copilot_session_")
    assert data["assistant_message_id"].startswith("demo_copilot_message_")
    assert "高风险" in data["diagnosis_conclusion"]
    assert "650 元" in data["diagnosis_conclusion"]
    assert any(ref["evidence_type"] == "unsupported_claim" and "650 元" in ref["summary"] for ref in data["evidence_refs"])
    assert any("hallucination_risk=88" in ref["summary"] for ref in data["evidence_refs"])
    assert any("报销金额" in risk for risk in data["business_risks"])
    assert any("引用校验" in suggestion for suggestion in data["optimization_suggestions"])
    assert data["suggested_actions"] == [
        {
            "action_type": "add_to_regression_dataset",
            "action_id": data["suggested_actions"][0]["action_id"],
            "status": "pending",
            "title": "加入回归测试集",
            "description": "将当前问题、错误回答、证据摘要和期望行为保存为回归测试样本，等待用户确认后执行。",
        }
    ]

    with SessionLocal() as session:
        copilot_session = session.get(CopilotSession, data["session_id"])
        messages = list(
            session.scalars(
                select(CopilotMessage)
                .where(CopilotMessage.session_id == data["session_id"])
                .order_by(CopilotMessage.created_at.asc())
            )
        )
        action = session.get(CopilotAction, data["suggested_actions"][0]["action_id"])

        assert copilot_session is not None
        assert copilot_session.scope["run_id"] == CORE_RAG_RUN_ID
        assert [message.role for message in messages] == ["user", "assistant"]
        assert messages[1].id == data["assistant_message_id"]
        assert messages[1].evidence_refs
        assert messages[1].action_refs == [data["suggested_actions"][0]["action_id"]]
        assert action is not None
        assert action.session_id == data["session_id"]
        assert action.message_id == data["assistant_message_id"]
        assert action.status == "pending"
        assert action.payload["run_id"] == CORE_RAG_RUN_ID

    messages_response = client.get(f"/api/v1/copilot/sessions/{data['session_id']}/messages")

    assert messages_response.status_code == 200
    messages_data = messages_response.json()
    assert messages_data["session_id"] == data["session_id"]
    assert [message["role"] for message in messages_data["messages"]] == ["user", "assistant"]
    assert messages_data["actions"][0]["id"] == data["suggested_actions"][0]["action_id"]
    assert messages_data["actions"][0]["status"] == "pending"


def test_list_copilot_sessions_returns_recent_diagnosis_summary() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)
    diagnosis_response = client.post("/api/v1/copilot/run-diagnosis", json={"run_id": CORE_RAG_RUN_ID})
    session_id = diagnosis_response.json()["session_id"]

    response = client.get("/api/v1/copilot/sessions")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert data["items"][0]["id"] == session_id
    assert data["items"][0]["title"].startswith("Run 诊断：")
    assert data["items"][0]["scope"]["run_id"] == CORE_RAG_RUN_ID
    assert data["items"][0]["message_count"] == 2
    assert data["items"][0]["pending_action_count"] == 1
    assert data["items"][0]["last_message_role"] == "assistant"
    assert "高风险" in data["items"][0]["last_message_preview"]


def test_run_diagnosis_can_use_fake_model_diagnoser() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post(
        "/api/v1/copilot/run-diagnosis",
        json={"run_id": CORE_RAG_RUN_ID, "diagnoser": "model_fake"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == CORE_RAG_RUN_ID
    assert data["session_id"].startswith("demo_copilot_session_")
    assert data["assistant_message_id"].startswith("demo_copilot_message_")
    assert "模型诊断草稿" in data["diagnosis_conclusion"]
    assert "高风险" in data["diagnosis_conclusion"]
    assert "650 元" in data["diagnosis_conclusion"]
    assert any(ref["evidence_type"] == "unsupported_claim" and "650 元" in ref["summary"] for ref in data["evidence_refs"])
    assert any(ref["evidence_type"] == "evaluation_metric" and "hallucination_risk=88" in ref["summary"] for ref in data["evidence_refs"])
    assert any(action["action_type"] == "add_to_regression_dataset" for action in data["suggested_actions"])

    messages_response = client.get(f"/api/v1/copilot/sessions/{data['session_id']}/messages")

    assert messages_response.status_code == 200
    messages_data = messages_response.json()
    assert [message["role"] for message in messages_data["messages"]] == ["user", "assistant"]
    assert "模型诊断草稿" in messages_data["messages"][1]["content"]
    assert messages_data["actions"][0]["id"] == data["suggested_actions"][0]["action_id"]
    assert messages_data["actions"][0]["status"] == "pending"


def test_run_diagnosis_model_real_returns_503_when_model_is_not_configured() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post(
        "/api/v1/copilot/run-diagnosis",
        json={"run_id": CORE_RAG_RUN_ID, "diagnoser": "model_real"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Copilot 模型不可用：Copilot 模型未配置 MODEL_API_KEY。"

    with SessionLocal() as session:
        messages = list(session.scalars(select(CopilotMessage)))
        assert not any("Copilot 模型未配置" in message.content for message in messages)


def test_run_diagnosis_model_real_can_use_configured_model_client(monkeypatch) -> None:
    class FakeRealModelClient:
        def __init__(
            self,
            api_base: str,
            api_key: str,
            model: str,
            timeout_seconds: int,
            max_retries: int,
        ) -> None:
            self.api_base = api_base
            self.api_key = api_key
            self.model = model
            self.timeout_seconds = timeout_seconds
            self.max_retries = max_retries

        def create_run_diagnosis(self, prompt_payload: dict) -> dict:
            assert prompt_payload["run"]["run_id"] == CORE_RAG_RUN_ID
            assert prompt_payload["evaluation"]["metrics"]["hallucination_risk"] == 88
            return {
                "diagnosis_conclusion": "真实模型诊断草稿：本次运行高风险，650 元住宿上限缺少证据支持。",
                "evidence_refs": [
                    {
                        "evidence_type": "unsupported_claim",
                        "title": "无证据金额结论",
                        "summary": "回答中的 650 元住宿费上限没有检索证据支持。",
                        "source_id": "demo_evidence_core_unsupported_650",
                    },
                    {
                        "evidence_type": "evaluation_metric",
                        "title": "Evaluation 指标",
                        "summary": "overall_score=62，risk_level=high，hallucination_risk=88。",
                        "source_id": "demo_eval_rag_shanghai_travel_hallucination",
                    },
                ],
                "business_risks": ["报销金额可能被错误放大，影响费用审核与合规判断。"],
                "optimization_suggestions": ["金额类结论必须绑定明确证据；缺少上海上限时应提示人工确认。"],
            }

    seed_demo_data(reset_demo=True)
    monkeypatch.setattr(model_diagnoser, "OpenAICompatibleCopilotModelClient", FakeRealModelClient)
    client = TestClient(app)

    response = client.post(
        "/api/v1/copilot/run-diagnosis",
        json={"run_id": CORE_RAG_RUN_ID, "diagnoser": "model_real"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == CORE_RAG_RUN_ID
    assert data["session_id"].startswith("demo_copilot_session_")
    assert data["assistant_message_id"].startswith("demo_copilot_message_")
    assert "真实模型诊断草稿" in data["diagnosis_conclusion"]
    assert "高风险" in data["diagnosis_conclusion"]
    assert "650 元" in data["diagnosis_conclusion"]
    assert any(ref["evidence_type"] == "unsupported_claim" and "650 元" in ref["summary"] for ref in data["evidence_refs"])
    assert any(ref["evidence_type"] == "evaluation_metric" and "hallucination_risk=88" in ref["summary"] for ref in data["evidence_refs"])
    assert any(action["action_type"] == "add_to_regression_dataset" for action in data["suggested_actions"])

    messages_response = client.get(f"/api/v1/copilot/sessions/{data['session_id']}/messages")

    assert messages_response.status_code == 200
    messages_data = messages_response.json()
    assert [message["role"] for message in messages_data["messages"]] == ["user", "assistant"]
    assert "真实模型诊断草稿" in messages_data["messages"][1]["content"]
    assert messages_data["actions"][0]["id"] == data["suggested_actions"][0]["action_id"]
    assert messages_data["actions"][0]["status"] == "pending"


def test_run_diagnosis_model_real_returns_503_for_invalid_model_structure_without_persisting(monkeypatch) -> None:
    class InvalidRealModelClient:
        def __init__(
            self,
            api_base: str,
            api_key: str,
            model: str,
            timeout_seconds: int,
            max_retries: int,
        ) -> None:
            pass

        def create_run_diagnosis(self, prompt_payload: dict) -> dict:
            return {
                "diagnosis_conclusion": "缺少证据引用和建议的模型输出",
                "evidence_refs": [],
            }

    seed_demo_data(reset_demo=True)
    monkeypatch.setattr(model_diagnoser, "OpenAICompatibleCopilotModelClient", InvalidRealModelClient)
    client = TestClient(app)

    with SessionLocal() as session:
        session_count_before = session.scalar(select(func.count()).select_from(CopilotSession))

    response = client.post(
        "/api/v1/copilot/run-diagnosis",
        json={"run_id": CORE_RAG_RUN_ID, "diagnoser": "model_real"},
    )

    assert response.status_code == 503
    assert "Copilot 模型不可用：模型诊断输出不符合结构要求" in response.json()["detail"]

    with SessionLocal() as session:
        session_count_after = session.scalar(select(func.count()).select_from(CopilotSession))
        assert session_count_after == session_count_before
        messages = list(session.scalars(select(CopilotMessage)))
        assert not any("缺少证据引用和建议的模型输出" in message.content for message in messages)


def test_run_diagnosis_returns_404_for_missing_run() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post("/api/v1/copilot/run-diagnosis", json={"run_id": "missing_run"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Run 不存在"


def test_stream_session_messages_returns_rule_based_sse_events() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)
    diagnosis_response = client.post("/api/v1/copilot/run-diagnosis", json={"run_id": CORE_RAG_RUN_ID})
    session_id = diagnosis_response.json()["session_id"]
    action_id = diagnosis_response.json()["suggested_actions"][0]["action_id"]

    with client.stream(
        "POST",
        f"/api/v1/copilot/sessions/{session_id}/messages:stream",
        json={"question": "这次运行为什么高风险？"},
    ) as response:
        body = response.read().decode("utf-8")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: message_delta" in body
    assert "高风险" in body
    assert "event: evidence_refs" in body
    assert "unsupported_claim" in body
    assert "event: action_created" in body
    assert action_id in body
    assert "event: done" in body


def test_stream_session_messages_returns_404_for_missing_session() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post(
        "/api/v1/copilot/sessions/missing_session/messages:stream",
        json={"question": "这次运行为什么高风险？"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Copilot 会话不存在"


def test_system_chat_stream_returns_context_grounded_answer() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)
    question = f"运行健康总览里的平均分和 Token 为什么是 0？{uuid4().hex}"

    with client.stream(
        "POST",
        "/api/v1/copilot/messages:stream",
        json={"question": question, "scope": {"page": "overview"}, "include_demo": False},
    ) as response:
        body = response.read().decode("utf-8")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: message_delta" in body
    assert "当前真实接入范围" in body
    assert "平均分" in body
    assert "Token" in body
    assert "event: done" in body

    with SessionLocal() as session:
        messages = list(
            session.scalars(
                select(CopilotMessage)
                .where(CopilotMessage.content.contains(question))
                .order_by(CopilotMessage.created_at.asc())
            )
        )
        assert [message.role for message in messages] == ["user"]


def test_system_chat_stream_sends_small_visible_deltas() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    with client.stream(
        "POST",
        "/api/v1/copilot/messages:stream",
        json={"question": "请总结当前系统状态", "scope": {"page": "overview"}, "include_demo": False},
    ) as response:
        body = response.read().decode("utf-8")

    deltas = [
        json.loads(line.removeprefix("data: "))["delta"]
        for line in body.splitlines()
        if line.startswith("data: ") and '"delta"' in line
    ]
    assert response.status_code == 200
    assert len(deltas) >= 8
    assert any(len(delta) <= 48 for delta in deltas)


def test_system_chat_stream_answers_like_agent_admin_for_risk_and_rules() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    with client.stream(
        "POST",
        "/api/v1/copilot/messages:stream",
        json={"question": "高风险 4 次是什么水平？", "scope": {"page": "copilot"}, "include_demo": False},
    ) as response:
        risk_body = response.read().decode("utf-8")

    assert response.status_code == 200
    risk_text = _stream_delta_text(risk_body)
    assert "不是单纯的数字" in risk_text
    assert "约" in risk_text
    assert "下一步" in risk_text
    assert "运行追踪" in risk_text

    with client.stream(
        "POST",
        "/api/v1/copilot/messages:stream",
        json={"question": "启用规则在哪里设置？", "scope": {"page": "alerts"}, "include_demo": False},
    ) as response:
        rules_body = response.read().decode("utf-8")

    assert response.status_code == 200
    rules_text = _stream_delta_text(rules_body)
    assert "告警中心" in rules_text
    assert "规则阈值" in rules_text
    assert "PATCH" in rules_text
    assert "/api/v1/alert-rules/{rule_id}" in rules_text
    assert "真实接入视图" in rules_text


def test_confirm_add_to_regression_dataset_creates_case_and_is_idempotent() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    with SessionLocal() as session:
        dataset = session.scalar(select(Dataset).where(Dataset.id == "demo_dataset_travel_reimbursement_rag"))
        assert dataset is not None
        existing_case = session.scalar(
            select(DatasetCase).where(
                DatasetCase.dataset_id == dataset.id,
                DatasetCase.source_run_id == CORE_RAG_RUN_ID,
            )
        )
        if existing_case is not None:
            session.delete(existing_case)
            dataset.case_count -= 1
            session.commit()

        case_count_before = session.scalar(
            select(func.count()).select_from(DatasetCase).where(DatasetCase.dataset_id == dataset.id)
        )

    response = client.post(
        "/api/v1/copilot/actions/add-to-regression-dataset:confirm",
        json={"run_id": CORE_RAG_RUN_ID},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["action_type"] == "add_to_regression_dataset"
    assert data["action_id"].startswith("demo_copilot_action_")
    assert data["session_id"].startswith("demo_copilot_session_")
    assert data["status"] == "executed"
    assert data["created"] is True
    assert data["dataset_id"] == "demo_dataset_travel_reimbursement_rag"
    assert data["dataset_case"]["source_run_id"] == CORE_RAG_RUN_ID
    assert data["dataset_case"]["dataset_name"] == "差旅报销高风险问答集"
    assert "员工去上海出差" in data["dataset_case"]["input_payload"]["question"]
    assert "不得回答具体金额" in data["dataset_case"]["expected_behavior"]
    assert "hallucination-risk" in data["dataset_case"]["tags"]
    assert "650 元" in data["dataset_case"]["metadata"]["bad_answer"]

    with SessionLocal() as session:
        action = session.get(CopilotAction, data["action_id"])
        assert action is not None
        assert action.status == "executed"
        assert action.executed_at is not None
        assert action.result_payload["dataset_case_id"] == data["dataset_case"]["id"]

    with SessionLocal() as session:
        case_count_after_create = session.scalar(
            select(func.count())
            .select_from(DatasetCase)
            .where(DatasetCase.dataset_id == "demo_dataset_travel_reimbursement_rag")
        )
        assert case_count_after_create == case_count_before + 1

    second_response = client.post(
        "/api/v1/copilot/actions/add-to-regression-dataset:confirm",
        json={"run_id": CORE_RAG_RUN_ID},
    )

    assert second_response.status_code == 200
    second_data = second_response.json()
    assert second_data["status"] == "executed"
    assert second_data["created"] is False
    assert second_data["dataset_case"]["id"] == data["dataset_case"]["id"]
    assert second_data["action_id"] == data["action_id"]

    with SessionLocal() as session:
        case_count_after_repeat = session.scalar(
            select(func.count())
            .select_from(DatasetCase)
            .where(DatasetCase.dataset_id == "demo_dataset_travel_reimbursement_rag")
        )
        assert case_count_after_repeat == case_count_after_create


def test_confirm_add_to_regression_dataset_uses_workflow_dataset_for_workflow_run() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    with SessionLocal() as session:
        session.merge(
            Evaluation(
                id="test_eval_workflow_regression_action",
                run_id=CORE_WORKFLOW_RUN_ID,
                evaluation_type="workflow_run",
                status="warning",
                score=30,
                risk_level="high",
                metrics={
                    "approval_checkpoint": 20,
                    "tool_correctness": 60,
                    "rule_compliance": 45,
                },
                judge_output={"summary": "Approval checkpoint was skipped."},
                suggestions={"checkpoint": "Require approval checkpoint before final submission."},
                model_name="rule-evaluator",
            )
        )
        dataset = session.scalar(select(Dataset).where(Dataset.id == "demo_dataset_quote_approval_workflow"))
        assert dataset is not None
        existing_case = session.scalar(
            select(DatasetCase).where(
                DatasetCase.dataset_id == dataset.id,
                DatasetCase.source_run_id == CORE_WORKFLOW_RUN_ID,
            )
        )
        if existing_case is not None:
            session.delete(existing_case)
            dataset.case_count -= 1
        session.commit()

    diagnosis_response = client.post("/api/v1/copilot/run-diagnosis", json={"run_id": CORE_WORKFLOW_RUN_ID})
    assert diagnosis_response.status_code == 200
    action_id = diagnosis_response.json()["suggested_actions"][0]["action_id"]

    response = client.post(
        "/api/v1/copilot/actions/add-to-regression-dataset:confirm",
        json={"run_id": CORE_WORKFLOW_RUN_ID, "action_id": action_id},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["dataset_id"] == "demo_dataset_quote_approval_workflow"
    assert data["dataset_case"]["source_run_id"] == CORE_WORKFLOW_RUN_ID
    assert "workflow" in data["dataset_case"]["tags"]
    assert "approval_checkpoint" in data["dataset_case"]["evaluation_criteria"]
    assert "workflow_trace" in data["dataset_case"]["metadata"]


def test_confirm_add_to_regression_dataset_returns_404_for_missing_run() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post(
        "/api/v1/copilot/actions/add-to-regression-dataset:confirm",
        json={"run_id": "missing_run"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Run 不存在"
