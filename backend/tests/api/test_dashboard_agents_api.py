from fastapi.testclient import TestClient

from app.main import app


DEMO_RAG_AGENT_ID = "demo_agent_enterprise_rag"
DEMO_RAG_RUN_ID = "demo_run_rag_shanghai_travel_hallucination"


def test_dashboard_overview_returns_metrics_rankings_and_recent_issues() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/dashboard/overview")

    assert response.status_code == 200
    data = response.json()
    metrics = data["metrics"]
    assert metrics["total_runs"] >= 30
    assert metrics["success_rate"] >= 0
    assert metrics["average_score"] >= 0
    assert metrics["high_risk_runs"] >= 1
    assert metrics["open_alerts"] >= 1
    assert metrics["total_tokens"] >= 0
    assert "estimated_cost" in metrics

    assert len(data["risk_trends"]) >= 1
    assert any(item["risk_level"] == "high" for item in data["risk_trends"])
    assert any(item["agent"]["id"] == DEMO_RAG_AGENT_ID for item in data["agent_risk_ranking"])
    assert any(item["object_id"] == DEMO_RAG_RUN_ID for item in data["recent_issues"])


def test_agents_api_returns_agent_detail_versions_and_health() -> None:
    client = TestClient(app)

    list_response = client.get("/api/v1/agents?page_size=10")
    assert list_response.status_code == 200
    agents = list_response.json()
    assert agents["total"] >= 2
    rag_agent = next(item for item in agents["items"] if item["id"] == DEMO_RAG_AGENT_ID)
    assert rag_agent["name"] == "企业知识库 RAG 助手"
    assert rag_agent["current_version"]["id"] == "demo_version_rag_v2"
    assert rag_agent["health"]["total_runs"] >= 1
    assert rag_agent["health"]["high_risk_runs"] >= 1
    assert rag_agent["health"]["open_alerts"] >= 1

    detail_response = client.get(f"/api/v1/agents/{DEMO_RAG_AGENT_ID}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["id"] == DEMO_RAG_AGENT_ID
    assert detail["owner"] == "AI 平台团队"
    assert detail["metadata"]["domain"] == "enterprise_knowledge_base"

    versions_response = client.get(f"/api/v1/agents/{DEMO_RAG_AGENT_ID}/versions")
    assert versions_response.status_code == 200
    versions = versions_response.json()
    assert versions["total"] >= 2
    assert any(item["id"] == "demo_version_rag_v1" for item in versions["items"])
    assert any(item["id"] == "demo_version_rag_v2" and item["is_active"] for item in versions["items"])

    health_response = client.get(f"/api/v1/agents/{DEMO_RAG_AGENT_ID}/health")
    assert health_response.status_code == 200
    health = health_response.json()
    assert health["agent_id"] == DEMO_RAG_AGENT_ID
    assert health["total_runs"] >= 1
    assert health["average_score"] >= 0
    assert health["recent_runs"][0]["id"]
