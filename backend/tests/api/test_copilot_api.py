from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.main import app
from app.modules.evaluations.models import Dataset, DatasetCase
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

    with SessionLocal() as session:
        case_count_after_repeat = session.scalar(
            select(func.count())
            .select_from(DatasetCase)
            .where(DatasetCase.dataset_id == "demo_dataset_travel_reimbursement_rag")
        )
        assert case_count_after_repeat == case_count_after_create


def test_confirm_add_to_regression_dataset_returns_404_for_missing_run() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.post(
        "/api/v1/copilot/actions/add-to-regression-dataset:confirm",
        json={"run_id": "missing_run"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Run 不存在"
