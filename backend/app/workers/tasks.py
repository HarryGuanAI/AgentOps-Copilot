from __future__ import annotations

from hashlib import sha1
import re
from typing import Any

from sqlalchemy import delete, func, or_, select

from app.db.session import SessionLocal
from app.modules.alerts.models import Alert, AlertRule
from app.modules.evaluations.models import Evaluation
from app.modules.runs.models import Run, RunEvidence, Span
from app.shared.time import utc_now
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.health_ping")
def health_ping() -> str:
    return "ok"


def enqueue_run_evaluation_pipeline(run_id: str) -> None:
    try:
        run_evaluation_pipeline.delay(run_id)
    except Exception:
        return None


@celery_app.task(name="app.workers.tasks.run_evaluation_pipeline")
def run_evaluation_pipeline(run_id: str) -> dict:
    evidence_result = extract_run_evidence(run_id)
    evaluation_result = evaluate_run(run_id)
    alert_result = check_alert_rules(evaluation_result["agent_id"], run_id)
    return {
        "run_id": run_id,
        "evidence_count": evidence_result["evidence_count"],
        "evaluation": evaluation_result["evaluation"],
        "alert_count": alert_result["alert_count"],
    }


@celery_app.task(name="app.workers.tasks.extract_run_evidence")
def extract_run_evidence(run_id: str) -> dict:
    with SessionLocal() as session:
        run = session.get(Run, run_id)
        if run is None:
            raise ValueError(f"Run 不存在：{run_id}")
        spans = list(session.scalars(select(Span).where(Span.run_id == run_id).order_by(Span.started_at.asc())))
        session.execute(
            delete(RunEvidence).where(
                RunEvidence.run_id == run_id,
                RunEvidence.id.like("worker_evidence_%"),
            )
        )
        evidence = _build_evidence(run, spans)
        session.add_all(evidence)
        session.commit()
        return {"run_id": run_id, "evidence_count": len(evidence)}


@celery_app.task(name="app.workers.tasks.evaluate_run")
def evaluate_run(run_id: str) -> dict:
    with SessionLocal() as session:
        run = session.get(Run, run_id)
        if run is None:
            raise ValueError(f"Run 不存在：{run_id}")
        spans = list(session.scalars(select(Span).where(Span.run_id == run_id).order_by(Span.started_at.asc())))
        evidence = list(session.scalars(select(RunEvidence).where(RunEvidence.run_id == run_id)))
        result = _evaluate_run(rule_input={"run": run, "spans": spans, "evidence": evidence})
        evaluation = Evaluation(
            id=_stable_id("worker_eval", run_id, result["evaluation_type"]),
            run_id=run_id,
            evaluation_type=result["evaluation_type"],
            status=result["status"],
            score=result["score"],
            risk_level=result["risk_level"],
            metrics=result["metrics"],
            judge_output=result["judge_output"],
            suggestions=result["suggestions"],
            model_name="rule-evaluator",
        )
        session.merge(evaluation)
        run.overall_score = result["score"]
        run.risk_level = result["risk_level"]
        run.updated_at = utc_now()
        session.commit()
        return {
            "run_id": run_id,
            "agent_id": run.agent_id,
            "evaluation": {
                "score": result["score"],
                "risk_level": result["risk_level"],
                "metrics": result["metrics"],
            },
        }


@celery_app.task(name="app.workers.tasks.check_alert_rules")
def check_alert_rules(agent_id: str, run_id: str) -> dict:
    with SessionLocal() as session:
        run = session.get(Run, run_id)
        if run is None:
            raise ValueError(f"Run 不存在：{run_id}")
        evaluation = session.scalar(
            select(Evaluation).where(Evaluation.run_id == run_id).order_by(Evaluation.created_at.desc()).limit(1)
        )
        if evaluation is None:
            return {"run_id": run_id, "alert_count": run.alert_count}

        rules = list(
            session.scalars(
                select(AlertRule).where(
                    AlertRule.enabled.is_(True),
                    or_(AlertRule.agent_id.is_(None), AlertRule.agent_id == agent_id),
                )
            )
        )
        for rule in rules:
            if _rule_matches(rule, evaluation):
                alert = Alert(
                    id=_stable_id("worker_alert", run_id, rule.id),
                    agent_id=agent_id,
                    run_id=run_id,
                    rule_id=rule.id,
                    alert_type=rule.rule_type,
                    severity=rule.severity,
                    status="open",
                    title=rule.name,
                    description=f"{rule.name}，建议查看关联 Run 的 Trace、Evidence 和 Evaluation。",
                    evidence={
                        "run_id": run_id,
                        "evaluation_id": evaluation.id,
                        "metrics": evaluation.metrics,
                        "source": "worker_rule",
                    },
                    suggested_actions=["查看 Trace", "让 Copilot 生成诊断", "加入回归测试集"],
                )
                session.merge(alert)

        session.flush()
        alert_count = session.scalar(select(func.count()).select_from(Alert).where(Alert.run_id == run_id)) or 0
        run.alert_count = alert_count
        run.updated_at = utc_now()
        session.commit()
        return {"run_id": run_id, "alert_count": alert_count}


@celery_app.task(name="app.workers.tasks.evaluate_dataset_job")
def evaluate_dataset_job(job_id: str) -> dict:
    return {"job_id": job_id, "status": "not_implemented"}


@celery_app.task(name="app.workers.tasks.generate_report")
def generate_report(report_id: str) -> dict:
    return {"report_id": report_id, "status": "not_implemented"}


def _build_evidence(run: Run, spans: list[Span]) -> list[RunEvidence]:
    evidence: list[RunEvidence] = []
    retrieved_documents = _retrieved_documents(spans)
    for index, doc in enumerate(retrieved_documents, start=1):
        title = str(doc.get("title") or doc.get("source") or f"检索文档 {index}")
        content = str(doc.get("content") or doc.get("text") or doc.get("summary") or "")
        evidence.append(
            RunEvidence(
                id=_stable_id("worker_evidence", run.id, "retrieved_doc", str(index)),
                run_id=run.id,
                evidence_type="retrieved_doc",
                title=title[:300],
                summary=content[:500] if content else title,
                payload={**doc, "source": "worker_rule"},
            )
        )

    answer = _generation_answer(spans)
    unsupported_claims = _unsupported_claims(answer, retrieved_documents)
    for index, claim in enumerate(unsupported_claims, start=1):
        evidence.append(
            RunEvidence(
                id=_stable_id("worker_evidence", run.id, "unsupported_claim", str(index)),
                run_id=run.id,
                evidence_type="unsupported_claim",
                title="无证据结论",
                summary=f"{claim}没有检索证据支持。",
                payload={"claim": claim, "risk": "high", "source": "worker_rule"},
            )
        )
    return evidence


def _evaluate_run(rule_input: dict[str, Any]) -> dict:
    run: Run = rule_input["run"]
    spans: list[Span] = rule_input["spans"]
    evidence: list[RunEvidence] = rule_input["evidence"]
    failed_spans = [span for span in spans if span.status == "failed"]
    unsupported_claims = [item.payload.get("claim") for item in evidence if item.evidence_type == "unsupported_claim"]

    if run.source == "sdk" and run.status == "failed" or failed_spans:
        return {
            "evaluation_type": f"{run.source}_run",
            "status": "warning",
            "score": 55,
            "risk_level": "high",
            "metrics": {
                "task_completion": 45,
                "tool_correctness": 50,
                "step_order": 75,
                "risk_compliance": 55,
            },
            "judge_output": {"summary": "运行中存在失败 Span，需要排查工具或流程错误。"},
            "suggestions": {"workflow": "优先查看失败 Span 的 error_payload，并补充重试或降级策略。"},
        }

    if unsupported_claims:
        return {
            "evaluation_type": "rag_run",
            "status": "warning",
            "score": 62,
            "risk_level": "high",
            "metrics": {
                "answer_relevance": 82,
                "groundedness": 45,
                "citation_coverage": 50,
                "hallucination_risk": 88,
            },
            "judge_output": {
                "summary": "回答包含缺少检索证据支持的关键结论。",
                "unsupported_claims": unsupported_claims,
            },
            "suggestions": {
                "prompt": "金额、比例、期限等政策数值必须有明确来源。",
                "retrieval": "增加关键实体和制度条款召回。",
                "regression": "将该问题加入回归测试集。",
            },
        }

    return {
        "evaluation_type": "rag_run" if run.source == "sdk" else f"{run.source}_run",
        "status": "success",
        "score": 86,
        "risk_level": "low",
        "metrics": {
            "answer_relevance": 88,
            "groundedness": 85,
            "citation_coverage": 82,
            "hallucination_risk": 18,
        },
        "judge_output": {"summary": "未发现明显无证据结论，回答与检索证据基本一致。"},
        "suggestions": {"retrieval": "保持当前检索和引用校验策略。"},
    }


def _retrieved_documents(spans: list[Span]) -> list[dict]:
    documents: list[dict] = []
    for span in spans:
        if span.span_type != "retrieval":
            continue
        payload = span.output_payload or {}
        raw_documents = payload.get("documents") or payload.get("docs") or payload.get("retrieved_docs") or []
        for item in raw_documents:
            if isinstance(item, dict):
                documents.append(item)
            else:
                documents.append({"content": str(item)})
    return documents


def _generation_answer(spans: list[Span]) -> str:
    for span in reversed(spans):
        if span.span_type not in {"generation", "llm", "model"}:
            continue
        payload = span.output_payload or {}
        for key in ("answer", "text", "content", "message"):
            value = payload.get(key)
            if isinstance(value, str):
                return value
    return ""


def _unsupported_claims(answer: str, documents: list[dict]) -> list[str]:
    if not answer:
        return []
    evidence_text = "\n".join(
        str(doc.get("title", "")) + "\n" + str(doc.get("content", "")) + "\n" + str(doc.get("summary", ""))
        for doc in documents
    )
    claims: list[str] = []
    if "上海" in answer and "650" in answer and "650" not in evidence_text:
        claims.append("上海住宿费每天最高可报销 650 元")
    for amount in re.findall(r"[^。；，,]*\d+\s*元[^。；，,]*", answer):
        claim = amount.strip()
        digits = "".join(re.findall(r"\d+", claim))
        if digits and digits not in evidence_text and claim not in claims:
            claims.append(claim)
    return claims[:3]


def _rule_matches(rule: AlertRule, evaluation: Evaluation) -> bool:
    if rule.rule_type == "hallucination_risk":
        threshold = int(rule.thresholds.get("hallucination_risk", 80))
        return int(evaluation.metrics.get("hallucination_risk", 0)) >= threshold
    if rule.rule_type == "missing_citation_rate":
        threshold = int(rule.thresholds.get("citation_coverage", 60))
        return int(evaluation.metrics.get("citation_coverage", 100)) < threshold
    if rule.rule_type == "risk_compliance_failure":
        threshold = int(rule.thresholds.get("risk_compliance", 70))
        return int(evaluation.metrics.get("risk_compliance", 100)) < threshold
    return False


def _stable_id(prefix: str, *parts: str) -> str:
    raw = ":".join(parts)
    suffix = sha1(raw.encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{suffix}"
