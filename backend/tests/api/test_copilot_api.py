from fastapi.testclient import TestClient

from app.main import app
from scripts.seed_demo_data import CORE_RAG_RUN_ID, seed_demo_data


def test_run_diagnosis_returns_evidence_grounded_static_diagnosis() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post("/api/v1/copilot/run-diagnosis", json={"run_id": CORE_RAG_RUN_ID})

    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == CORE_RAG_RUN_ID
    assert "高风险" in data["diagnosis_conclusion"]
    assert "650 元" in data["diagnosis_conclusion"]
    assert any(ref["evidence_type"] == "unsupported_claim" and "650 元" in ref["summary"] for ref in data["evidence_refs"])
    assert any("hallucination_risk=88" in ref["summary"] for ref in data["evidence_refs"])
    assert any("报销金额" in risk for risk in data["business_risks"])
    assert any("引用校验" in suggestion for suggestion in data["optimization_suggestions"])
    assert data["suggested_actions"] == [
        {
            "action_type": "add_to_regression_dataset",
            "status": "pending",
            "title": "加入回归测试集",
            "description": "将当前问题、错误回答、证据摘要和期望行为保存为回归测试样本，等待用户确认后执行。",
        }
    ]


def test_run_diagnosis_returns_404_for_missing_run() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post("/api/v1/copilot/run-diagnosis", json={"run_id": "missing_run"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Run 不存在"
