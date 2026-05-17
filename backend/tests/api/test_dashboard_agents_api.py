from fastapi.testclient import TestClient
from uuid import uuid4

from app.main import app
from app.db.session import SessionLocal
from app.modules.agents.models import Agent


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


def test_real_overview_estimates_usage_from_spans_when_run_usage_is_missing() -> None:
    client = TestClient(app)
    trace_id = f"trace_real_usage_{uuid4().hex}"
    agent_name = f"Usage Estimate RAG {uuid4().hex}"
    payload = {
        "run": {
            "trace_id": trace_id,
            "agent_name": agent_name,
            "agent_type": "rag",
            "agent_version": "v1",
            "environment": "dev",
            "integration_type": "http",
            "model_name": "deepseek-chat",
            "user_input": "请总结费用报销制度中差旅住宿和发票要求。",
            "status": "success",
            "started_at": "2026-05-17T08:00:00Z",
            "ended_at": "2026-05-17T08:00:02Z",
            "metadata": {"request_id": "usage-estimate-test"},
        },
        "spans": [
            {
                "span_id": "retrieval-1",
                "span_type": "retrieval",
                "name": "pgvector_hybrid_search",
                "status": "success",
                "started_at": "2026-05-17T08:00:00Z",
                "ended_at": "2026-05-17T08:00:01Z",
                "input_payload": {"query": "差旅住宿 发票 要求", "top_k": 5},
                "output_payload": {
                    "documents": [
                        {
                            "title": "费用报销与差旅管理制度",
                            "content": "住宿报销需要酒店发票、出差审批单和行程记录。",
                        }
                    ]
                },
            },
            {
                "span_id": "generation-1",
                "span_type": "generation",
                "name": "deepseek_stream_chat",
                "status": "success",
                "started_at": "2026-05-17T08:00:01Z",
                "ended_at": "2026-05-17T08:00:02Z",
                "input_payload": {"prompt": "基于检索证据回答用户问题"},
                "output_payload": {"answer": "差旅住宿报销需要酒店发票、出差审批单和行程记录。"},
            },
        ],
    }

    try:
        ingest_response = client.post(
            "/api/v1/ingest/traces",
            json=payload,
            headers={"X-AgentOps-Api-Key": "change-me"},
        )
        assert ingest_response.status_code == 202

        overview_response = client.get("/api/v1/dashboard/overview?include_demo=false")

        assert overview_response.status_code == 200
        metrics = overview_response.json()["metrics"]
        assert metrics["total_tokens"] > 0
        assert float(metrics["estimated_cost"]) > 0

        run_response = client.get(f"/api/v1/runs/{ingest_response.json()['run_id']}")
        assert run_response.status_code == 200
        run_detail = run_response.json()
        assert run_detail["overall_score"] is None
        assert run_detail["risk_level"] is None

        agent_id = ingest_response.json()["agent"]["id"]
        agent_response = client.get(f"/api/v1/agents/{agent_id}")
        assert agent_response.status_code == 200
        health = agent_response.json()["health"]
        assert health["total_tokens"] > 0
        assert float(health["estimated_cost"]) > 0
        assert health["average_score"] is None
    finally:
        with SessionLocal() as session:
            agent = session.query(Agent).filter(Agent.name == agent_name).first()
            if agent is not None:
                session.delete(agent)
                session.commit()
