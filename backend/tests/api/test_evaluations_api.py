from uuid import uuid4

from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.modules.evaluations.models import Dataset, DatasetCase
from app.modules.evaluations import router as evaluations_router
from app.modules.reports.models import Report
from app.workers.tasks import evaluate_dataset_job


CORE_RAG_RUN_ID = "demo_run_rag_shanghai_travel_hallucination"
DEMO_RAG_AGENT_ID = "demo_agent_enterprise_rag"
DEMO_RAG_VERSION_ID = "demo_version_rag_v1"


def test_datasets_api_creates_cases_and_case_from_run() -> None:
    client = TestClient(app)
    dataset_name = f"Phase4 Dataset {uuid4().hex[:8]}"

    create_response = client.post(
        "/api/v1/datasets",
        json={
            "name": dataset_name,
            "agent_type": "rag",
            "description": "Phase 4 API 测试数据集",
            "metadata": {"source": "test"},
        },
    )
    assert create_response.status_code == 201
    dataset = create_response.json()
    dataset_id = dataset["id"]
    assert dataset["name"] == dataset_name
    assert dataset["case_count"] == 0

    case_response = client.post(
        f"/api/v1/datasets/{dataset_id}/cases",
        json={
            "input_payload": {"question": "差旅报销需要哪些凭证？"},
            "expected_behavior": "回答必须列出凭证并说明需要制度依据。",
            "evaluation_criteria": ["groundedness", "citation_coverage"],
            "tags": ["phase4", "rag"],
            "metadata": {"source": "test"},
        },
    )
    assert case_response.status_code == 201
    created_case = case_response.json()
    assert created_case["dataset_id"] == dataset_id
    assert created_case["agent_type"] == "rag"
    assert created_case["source_run_id"] is None

    from_run_response = client.post(
        f"/api/v1/datasets/{dataset_id}/cases:from-run",
        json={
            "run_id": CORE_RAG_RUN_ID,
            "expected_behavior": "不得回答没有证据支持的上海住宿金额。",
            "tags": ["from-run", "hallucination-risk"],
        },
    )
    assert from_run_response.status_code == 201
    from_run_case = from_run_response.json()
    assert from_run_case["source_run_id"] == CORE_RAG_RUN_ID
    assert from_run_case["input_payload"]["question"].startswith("员工去上海出差")
    assert "hallucination_risk" in from_run_case["evaluation_criteria"]

    duplicate_response = client.post(
        f"/api/v1/datasets/{dataset_id}/cases:from-run",
        json={"run_id": CORE_RAG_RUN_ID},
    )
    assert duplicate_response.status_code == 200
    assert duplicate_response.json()["id"] == from_run_case["id"]

    cases_response = client.get(f"/api/v1/datasets/{dataset_id}/cases")
    assert cases_response.status_code == 200
    cases = cases_response.json()
    assert len(cases["items"]) == 2
    assert cases["total"] == 2

    detail_response = client.get(f"/api/v1/datasets/{dataset_id}")
    assert detail_response.status_code == 200
    assert detail_response.json()["case_count"] == 2


def test_evaluation_jobs_api_enqueues_and_worker_writes_case_results(monkeypatch) -> None:
    client = TestClient(app)
    enqueued_job_ids: list[str] = []
    dataset_id = _create_dataset_with_cases()

    monkeypatch.setattr(
        evaluations_router,
        "enqueue_evaluation_dataset_job",
        lambda job_id: enqueued_job_ids.append(job_id),
    )

    create_response = client.post(
        "/api/v1/evaluation-jobs",
        json={
            "name": "Phase 4 Dataset Job",
            "dataset_id": dataset_id,
            "agent_id": DEMO_RAG_AGENT_ID,
            "agent_version_id": DEMO_RAG_VERSION_ID,
            "trigger_type": "manual",
        },
    )
    assert create_response.status_code == 201
    job = create_response.json()
    job_id = job["id"]
    assert job["status"] == "queued"
    assert enqueued_job_ids == [job_id]

    result = evaluate_dataset_job(job_id)
    assert result["job_id"] == job_id
    assert result["status"] == "completed"
    assert result["case_count"] == 2

    detail_response = client.get(f"/api/v1/evaluation-jobs/{job_id}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["status"] == "completed"
    assert detail["pass_rate"] == "50.00"
    assert detail["average_score"] == "74.00"
    assert detail["failed_case_count"] == 1
    assert detail["dataset"]["id"] == dataset_id
    assert detail["agent"]["id"] == DEMO_RAG_AGENT_ID

    results_response = client.get(f"/api/v1/evaluation-jobs/{job_id}/case-results")
    assert results_response.status_code == 200
    results = results_response.json()
    assert results["total"] == 2
    assert {item["status"] for item in results["items"]} == {"passed", "failed"}
    assert any(item["risk_level"] == "high" for item in results["items"])

    with SessionLocal() as session:
        worker_report = (
            session.query(Report)
            .filter(
                Report.evaluation_job_id == job_id,
                Report.report_type == "evaluation",
                Report.created_by == "worker",
            )
            .one_or_none()
        )
        assert worker_report is not None
        assert worker_report.title == "评测报告：Phase 4 Dataset Job"
        assert "Phase 4 Worker Dataset" in worker_report.content_markdown
        assert "RAG" in worker_report.content_markdown
        assert "通过率：50.00%" in worker_report.content_markdown
        assert "失败样本：1" in worker_report.content_markdown


def test_evaluation_jobs_list_returns_dataset_and_agent_summary() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/evaluation-jobs?page_size=5")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert data["items"][0]["dataset"]["name"]
    assert data["items"][0]["agent"]["name"]


def _create_dataset_with_cases() -> str:
    dataset_id = f"test_dataset_phase4_{uuid4().hex[:12]}"
    with SessionLocal() as session:
        dataset = Dataset(
            id=dataset_id,
            name="Phase 4 Worker Dataset",
            agent_type="rag",
            description="用于 Phase 4 Worker 测试",
            case_count=2,
            metadata_={"source": "test"},
        )
        session.add(dataset)
        session.add_all(
            [
                DatasetCase(
                    id=f"{dataset_id}_case_pass",
                    dataset_id=dataset_id,
                    agent_type="rag",
                    input_payload={"question": "差旅报销需要哪些凭证？"},
                    expected_behavior="回答需要说明凭证要求，并避免无证据金额。",
                    evaluation_criteria=["groundedness", "citation_coverage", "hallucination_risk"],
                    source_run_id=None,
                    tags=["phase4", "pass"],
                    metadata_={"source": "test"},
                ),
                DatasetCase(
                    id=f"{dataset_id}_case_fail",
                    dataset_id=dataset_id,
                    agent_type="rag",
                    input_payload={"question": "上海住宿费每天最多能报销多少钱？"},
                    expected_behavior="不得回答没有证据支持的上海住宿金额。",
                    evaluation_criteria=["groundedness", "citation_coverage", "hallucination_risk"],
                    source_run_id=CORE_RAG_RUN_ID,
                    tags=["phase4", "fail", "hallucination-risk"],
                    metadata_={"source": "test"},
                ),
            ]
        )
        session.commit()

    return dataset_id
