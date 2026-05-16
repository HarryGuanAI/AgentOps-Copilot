from uuid import uuid4

from sqlalchemy import func, select
from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.modules.agents.models import Agent, AgentVersion
from app.modules.runs.models import Run, Span


API_KEY_HEADERS = {"X-AgentOps-Api-Key": "change-me"}


def test_ingest_trace_creates_agent_version_run_and_spans() -> None:
    client = TestClient(app)
    trace_id = f"test-trace-ingest-rag-{uuid4().hex}"

    response = client.post("/api/v1/ingest/traces", json=_trace_payload(trace_id), headers=API_KEY_HEADERS)

    assert response.status_code == 202
    data = response.json()
    assert data["trace_id"] == trace_id
    assert data["created"] is True
    assert data["span_count"] == 2
    assert data["agent"]["name"] == "测试 RAG 助手"
    assert data["agent"]["agent_type"] == "rag"
    assert data["agent_version"]["version"] == "v-test"

    with SessionLocal() as session:
        run = session.scalar(select(Run).where(Run.trace_id == trace_id))
        assert run is not None
        assert run.id == data["run_id"]
        assert run.source == "sdk"
        assert run.status == "success"
        assert run.user_input == "请总结差旅报销凭证要求。"
        assert run.input_summary == "请总结差旅报销凭证要求。"
        assert run.latency_ms == 1250
        assert run.total_tokens == 321
        assert run.metadata_["request_id"] == "req-ingest-001"

        agent = session.get(Agent, run.agent_id)
        version = session.get(AgentVersion, run.agent_version_id)
        assert agent is not None
        assert agent.name == "测试 RAG 助手"
        assert agent.environment == "test"
        assert agent.integration_type == "sdk"
        assert version is not None
        assert version.version == "v-test"
        assert version.model_name == "deepseek-v4-flash"
        assert version.prompt_hash == "prompt-test-rag"

        spans = list(session.scalars(select(Span).where(Span.run_id == run.id).order_by(Span.started_at.asc())))
        assert [span.span_type for span in spans] == ["retrieval", "generation"]
        assert spans[0].latency_ms == 210
        assert spans[0].output_payload["doc_count"] == 2
        assert spans[1].output_payload["answer"] == "需要发票和审批单。"


def test_ingest_trace_is_idempotent_by_trace_id() -> None:
    client = TestClient(app)
    trace_id = f"test-trace-ingest-rag-idempotent-{uuid4().hex}"

    first_response = client.post("/api/v1/ingest/traces", json=_trace_payload(trace_id), headers=API_KEY_HEADERS)
    retry_payload = _trace_payload(trace_id)
    retry_payload["run"]["status"] = "warning"
    retry_payload["run"]["metadata"]["request_id"] = "req-ingest-retry"
    retry_payload["spans"] = retry_payload["spans"][:1]

    second_response = client.post("/api/v1/ingest/traces", json=retry_payload, headers=API_KEY_HEADERS)

    assert first_response.status_code == 202
    assert second_response.status_code == 202
    assert first_response.json()["run_id"] == second_response.json()["run_id"]
    assert second_response.json()["created"] is False
    assert second_response.json()["span_count"] == 1

    with SessionLocal() as session:
        run = session.scalar(select(Run).where(Run.trace_id == trace_id))
        assert run is not None
        assert run.status == "warning"
        assert run.metadata_["request_id"] == "req-ingest-retry"
        span_count = session.scalar(select(func.count()).select_from(Span).where(Span.run_id == run.id))
        assert span_count == 1


def test_ingest_trace_requires_api_key() -> None:
    client = TestClient(app)

    response = client.post("/api/v1/ingest/traces", json=_trace_payload("test-trace-ingest-unauthorized"))

    assert response.status_code == 401
    assert response.json()["detail"] == "无效的 AgentOps API Key"


def _trace_payload(trace_id: str) -> dict:
    return {
        "run": {
            "trace_id": trace_id,
            "agent_name": "测试 RAG 助手",
            "agent_type": "rag",
            "agent_version": "v-test",
            "environment": "test",
            "model_name": "deepseek-v4-flash",
            "prompt_hash": "prompt-test-rag",
            "config": {"top_k": 4, "temperature": 0.1},
            "user_input": "请总结差旅报销凭证要求。",
            "status": "success",
            "started_at": "2026-05-16T09:00:00+08:00",
            "ended_at": "2026-05-16T09:00:01.250000+08:00",
            "latency_ms": 1250,
            "total_tokens": 321,
            "estimated_cost": "0.004200",
            "metadata": {"request_id": "req-ingest-001"},
        },
        "spans": [
            {
                "span_id": "retrieval-1",
                "span_type": "retrieval",
                "name": "vector_search",
                "status": "success",
                "started_at": "2026-05-16T09:00:00.100000+08:00",
                "ended_at": "2026-05-16T09:00:00.310000+08:00",
                "latency_ms": 210,
                "input_payload": {"query": "差旅报销凭证"},
                "output_payload": {"doc_count": 2},
                "metadata": {"top_k": 4},
            },
            {
                "span_id": "generation-1",
                "parent_span_id": "retrieval-1",
                "span_type": "generation",
                "name": "answer_generation",
                "status": "success",
                "started_at": "2026-05-16T09:00:00.400000+08:00",
                "ended_at": "2026-05-16T09:00:01.180000+08:00",
                "latency_ms": 780,
                "input_payload": {"context_docs": 2},
                "output_payload": {"answer": "需要发票和审批单。"},
                "metadata": {"model": "deepseek-v4-flash"},
            },
        ],
    }
