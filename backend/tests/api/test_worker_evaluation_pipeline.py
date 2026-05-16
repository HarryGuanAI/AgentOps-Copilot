from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import SessionLocal
from app.main import app
from app.modules.alerts.models import Alert, AlertRule
from app.modules.evaluations.models import Evaluation
from app.modules.ingest import router as ingest_router
from app.modules.runs.models import Run, RunEvidence
from app.workers import tasks as worker_tasks
from app.workers.tasks import extract_run_evidence, evaluate_run, run_evaluation_pipeline


API_KEY_HEADERS = {"X-AgentOps-Api-Key": "change-me"}


def test_ingest_trace_enqueues_run_evaluation_pipeline(monkeypatch) -> None:
    client = TestClient(app)
    trace_id = f"test-trace-worker-enqueue-{uuid4().hex}"
    enqueued_run_ids: list[str] = []

    monkeypatch.setattr(
        ingest_router,
        "enqueue_run_evaluation_pipeline",
        lambda run_id: enqueued_run_ids.append(run_id),
    )

    response = client.post("/api/v1/ingest/traces", json=_rag_payload(trace_id), headers=API_KEY_HEADERS)

    assert response.status_code == 202
    assert enqueued_run_ids == [response.json()["run_id"]]


def test_run_evaluation_pipeline_creates_evidence_evaluation_and_alert(monkeypatch) -> None:
    client = TestClient(app)
    trace_id = f"test-trace-worker-pipeline-{uuid4().hex}"
    rule_id = f"test_rule_hallucination_{uuid4().hex}"
    monkeypatch.setattr(ingest_router, "enqueue_run_evaluation_pipeline", lambda run_id: None)

    response = client.post("/api/v1/ingest/traces", json=_rag_payload(trace_id), headers=API_KEY_HEADERS)
    assert response.status_code == 202
    run_id = response.json()["run_id"]

    with SessionLocal() as session:
        run = session.get(Run, run_id)
        assert run is not None
        session.merge(
            AlertRule(
                id=rule_id,
                name="测试高幻觉风险告警",
                rule_type="hallucination_risk",
                agent_id=run.agent_id,
                enabled=True,
                thresholds={"hallucination_risk": 80},
                window_minutes=60,
                severity="critical",
            )
        )
        session.commit()

    result = run_evaluation_pipeline(run_id)

    assert result["run_id"] == run_id
    assert result["evidence_count"] >= 2
    assert result["evaluation"]["risk_level"] == "high"
    assert result["alert_count"] >= 1

    with SessionLocal() as session:
        evidence = list(session.scalars(select(RunEvidence).where(RunEvidence.run_id == run_id)))
        evaluation = session.scalar(select(Evaluation).where(Evaluation.run_id == run_id))
        alerts = list(session.scalars(select(Alert).where(Alert.run_id == run_id)))
        run = session.get(Run, run_id)

        assert any(item.evidence_type == "retrieved_doc" for item in evidence)
        assert any(item.evidence_type == "unsupported_claim" and "650 元" in (item.summary or "") for item in evidence)
        assert evaluation is not None
        assert evaluation.score == 62
        assert evaluation.metrics["hallucination_risk"] == 88
        assert evaluation.judge_output["unsupported_claims"] == ["上海住宿费每天最高可报销 650 元"]
        assert run is not None
        assert run.overall_score == 62
        assert run.risk_level == "high"
        assert run.alert_count >= 1
        assert any(alert.rule_id == rule_id for alert in alerts)
        assert any(alert.alert_type == "hallucination_risk" and alert.status == "open" for alert in alerts)


def test_evaluate_run_can_use_real_model_evaluator_when_enabled(monkeypatch) -> None:
    client = TestClient(app)
    trace_id = f"test-trace-worker-model-evaluator-{uuid4().hex}"
    monkeypatch.setattr(ingest_router, "enqueue_run_evaluation_pipeline", lambda run_id: None)

    response = client.post("/api/v1/ingest/traces", json=_rag_payload(trace_id), headers=API_KEY_HEADERS)
    assert response.status_code == 202
    run_id = response.json()["run_id"]
    extract_run_evidence(run_id)

    def fake_real_model_evaluator(run: Run, spans: list, evidence: list) -> dict:
        assert run.id == run_id
        assert any(span.span_type == "generation" for span in spans)
        assert any(item.evidence_type == "unsupported_claim" for item in evidence)
        return {
            "evaluation_type": "rag_run",
            "status": "warning",
            "score": 71,
            "risk_level": "medium",
            "metrics": {
                "answer_relevance": 80,
                "groundedness": 66,
                "citation_coverage": 70,
                "hallucination_risk": 61,
            },
            "judge_output": {"summary": "DeepSeek evaluator judged the answer as medium risk."},
            "suggestions": {"retrieval": "Add city-specific reimbursement evidence."},
        }

    monkeypatch.setattr(worker_tasks.settings, "EVALUATOR_MODE", "model_real", raising=False)
    monkeypatch.setattr(worker_tasks, "evaluate_run_with_real_model", fake_real_model_evaluator)

    result = evaluate_run(run_id)

    assert result["evaluation"]["score"] == 71
    assert result["evaluation"]["risk_level"] == "medium"
    assert result["evaluation"]["metrics"]["hallucination_risk"] == 61

    with SessionLocal() as session:
        evaluation = session.scalar(select(Evaluation).where(Evaluation.run_id == run_id))
        run = session.get(Run, run_id)

        assert evaluation is not None
        assert evaluation.score == 71
        assert evaluation.risk_level == "medium"
        assert evaluation.model_name == worker_tasks.settings.EVALUATOR_MODEL
        assert run is not None
        assert run.overall_score == 71
        assert run.risk_level == "medium"


def _rag_payload(trace_id: str) -> dict:
    return {
        "run": {
            "trace_id": trace_id,
            "agent_name": "测试 Worker RAG 助手",
            "agent_type": "rag",
            "agent_version": "v-worker",
            "environment": "test",
            "model_name": "deepseek-v4-flash",
            "prompt_hash": "prompt-worker-rag",
            "config": {"top_k": 2, "temperature": 0.1},
            "user_input": "员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？",
            "status": "success",
            "started_at": "2026-05-16T09:00:00+08:00",
            "ended_at": "2026-05-16T09:00:01.250000+08:00",
            "latency_ms": 1250,
            "metadata": {"request_id": "req-worker-001"},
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
                "input_payload": {"query": "上海 出差 住宿费 凭证"},
                "output_payload": {
                    "documents": [
                        {
                            "title": "差旅报销制度 第 5.1 节",
                            "content": "住宿报销需提供酒店发票和出差审批单。",
                            "score": 0.82,
                        }
                    ]
                },
                "metadata": {"top_k": 2},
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
                "input_payload": {"context_docs": 1},
                "output_payload": {
                    "answer": "上海住宿费每天最高可报销 650 元，需要酒店发票和出差审批单。"
                },
                "metadata": {"model": "deepseek-v4-flash"},
            },
        ],
    }
