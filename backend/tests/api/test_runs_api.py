from fastapi.testclient import TestClient

from app.main import app
from scripts.seed_demo_data import CORE_RAG_RUN_ID, CORE_RAG_TRACE_ID, seed_demo_data


def test_runs_api_lists_high_risk_rag_runs() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    response = client.get("/api/v1/runs", params={"agent_type": "rag", "risk_level": "high"})

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(item["trace_id"] == CORE_RAG_TRACE_ID for item in data["items"])


def test_trace_detail_api_returns_core_rag_evidence_and_evaluation() -> None:
    seed_demo_data(reset_demo=True)
    client = TestClient(app)

    run_response = client.get(f"/api/v1/runs/{CORE_RAG_RUN_ID}")
    spans_response = client.get(f"/api/v1/runs/{CORE_RAG_RUN_ID}/spans")
    evidence_response = client.get(f"/api/v1/runs/{CORE_RAG_RUN_ID}/evidence")
    evaluation_response = client.get(f"/api/v1/runs/{CORE_RAG_RUN_ID}/evaluation")

    assert run_response.status_code == 200
    assert run_response.json()["overall_score"] == 62
    assert run_response.json()["risk_level"] == "high"

    spans = spans_response.json()
    assert spans_response.status_code == 200
    assert [span["span_type"] for span in spans] == [
        "request",
        "intent",
        "retrieval",
        "generation",
        "citation_check",
        "evaluation",
    ]

    evidence = evidence_response.json()
    assert evidence_response.status_code == 200
    assert any(item["evidence_type"] == "unsupported_claim" for item in evidence)

    evaluation = evaluation_response.json()
    assert evaluation_response.status_code == 200
    assert evaluation["metrics"]["hallucination_risk"] == 88
