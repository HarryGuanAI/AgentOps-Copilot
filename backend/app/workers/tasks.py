from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha1
import re
from typing import Any

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.agents.models import Agent, AgentVersion
from app.modules.alerts.models import Alert, AlertRule
from app.modules.evaluations.models import Dataset, DatasetCase, Evaluation, EvaluationCaseResult, EvaluationJob
from app.modules.evaluations.model_evaluator import evaluate_run_with_real_model
from app.modules.reports.models import Report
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


def enqueue_evaluation_dataset_job(job_id: str) -> None:
    try:
        evaluate_dataset_job.delay(job_id)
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
        result, model_name = _evaluate_run_for_config(run=run, spans=spans, evidence=evidence)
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
            model_name=model_name,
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


def _evaluate_run_for_config(run: Run, spans: list[Span], evidence: list[RunEvidence]) -> tuple[dict, str]:
    mode = settings.EVALUATOR_MODE
    if mode == "rule":
        return _evaluate_run(rule_input={"run": run, "spans": spans, "evidence": evidence}), "rule-evaluator"
    if mode == "model_real":
        return evaluate_run_with_real_model(run, spans, evidence), settings.EVALUATOR_MODEL
    raise ValueError(f"不支持的 EVALUATOR_MODE：{mode}")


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
    with SessionLocal() as session:
        job = session.get(EvaluationJob, job_id)
        if job is None:
            raise ValueError(f"Evaluation Job 不存在：{job_id}")
        if job.status == "completed":
            results = list(
                session.scalars(
                    select(EvaluationCaseResult)
                    .where(EvaluationCaseResult.job_id == job_id)
                    .order_by(EvaluationCaseResult.created_at.asc())
                )
            )
            report = _upsert_evaluation_job_report(session, job, results)
            session.commit()
            return {"job_id": job_id, "status": "completed", "case_count": len(results), "report_id": report.id}

        job.status = "running"
        job.started_at = utc_now()
        job.error_message = None
        session.flush()

        cases = list(
            session.scalars(
                select(DatasetCase)
                .where(DatasetCase.dataset_id == job.dataset_id)
                .order_by(DatasetCase.created_at.asc())
            )
        )
        session.execute(delete(EvaluationCaseResult).where(EvaluationCaseResult.job_id == job_id))
        results = [_evaluate_dataset_case(job, case) for case in cases]
        session.add_all(results)

        total = len(results)
        passed = len([item for item in results if item.status == "passed"])
        failed = total - passed
        score_sum = sum(item.score for item in results)
        job.status = "completed"
        job.pass_rate = _decimal_percent(passed, total)
        job.average_score = _decimal_average(score_sum, total)
        job.failed_case_count = failed
        job.risk_summary = {
            "low": len([item for item in results if item.risk_level == "low"]),
            "medium": len([item for item in results if item.risk_level == "medium"]),
            "high": len([item for item in results if item.risk_level == "high"]),
        }
        job.summary = {
            "case_count": total,
            "passed_case_count": passed,
            "failed_case_count": failed,
            "source": "worker_rule",
        }
        job.finished_at = utc_now()
        report = _upsert_evaluation_job_report(session, job, results)
        session.commit()
        return {"job_id": job_id, "status": "completed", "case_count": total, "report_id": report.id}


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


def _evaluate_dataset_case(job: EvaluationJob, case: DatasetCase) -> EvaluationCaseResult:
    is_high_risk = "hallucination-risk" in case.tags or case.source_run_id is not None
    score = 62 if is_high_risk else 86
    risk_level = "high" if is_high_risk else "low"
    status = "failed" if is_high_risk else "passed"
    metrics = (
        {"groundedness": 45, "citation_coverage": 50, "hallucination_risk": 88}
        if is_high_risk
        else {"groundedness": 86, "citation_coverage": 84, "hallucination_risk": 18}
    )
    return EvaluationCaseResult(
        id=_stable_id("worker_case_result", job.id, case.id),
        job_id=job.id,
        dataset_case_id=case.id,
        status=status,
        score=score,
        risk_level=risk_level,
        metrics=metrics,
        actual_output={
            "mode": "rule_simulation",
            "agent_id": job.agent_id,
            "agent_version_id": job.agent_version_id,
            "input": case.input_payload,
        },
        judge_output={
            "summary": "样本命中高风险标签或来源 Run，判定为需要修复的回归样本。"
            if is_high_risk
            else "样本未命中高风险标签，规则版评测判定通过。"
        },
        suggestions={
            "action": "强化引用校验并加入发布前必测。"
            if is_high_risk
            else "保持当前策略，并继续扩充边界样本。"
        },
    )


def _upsert_evaluation_job_report(
    session: Session,
    job: EvaluationJob,
    results: list[EvaluationCaseResult],
) -> Report:
    report_id = _stable_id("worker_eval_report", job.id)
    title = f"评测报告：{job.name}"
    content = _evaluation_job_report_markdown(session, job, results)
    report = session.get(Report, report_id)
    if report is None:
        report = Report(
            id=report_id,
            report_type="evaluation",
            title=title,
            scope={
                "source": "worker",
                "dataset_id": job.dataset_id,
                "evaluation_job_id": job.id,
                "agent_id": job.agent_id,
                "agent_version_id": job.agent_version_id,
            },
            content_markdown=content,
            agent_id=job.agent_id,
            run_id=None,
            evaluation_job_id=job.id,
            created_by="worker",
        )
        session.add(report)
        session.flush()
        return report

    report.title = title
    report.scope = {
        "source": "worker",
        "dataset_id": job.dataset_id,
        "evaluation_job_id": job.id,
        "agent_id": job.agent_id,
        "agent_version_id": job.agent_version_id,
    }
    report.content_markdown = content
    report.agent_id = job.agent_id
    report.evaluation_job_id = job.id
    report.created_by = "worker"
    session.flush()
    return report


def _evaluation_job_report_markdown(
    session: Session,
    job: EvaluationJob,
    results: list[EvaluationCaseResult],
) -> str:
    first_case = session.get(DatasetCase, results[0].dataset_case_id) if results else None
    dataset = first_case.dataset if first_case is not None else session.get(Dataset, job.dataset_id)
    agent = session.get(Agent, job.agent_id)
    version = session.get(AgentVersion, job.agent_version_id) if job.agent_version_id else None
    dataset_name = dataset.name if dataset is not None else job.dataset_id
    agent_name = agent.name if agent is not None else job.agent_id
    version_name = version.version if version is not None else "未指定版本"
    pass_rate = _decimal_text(job.pass_rate)
    average_score = _decimal_text(job.average_score)
    failed_count = job.failed_case_count
    risk_summary = job.risk_summary or {}
    lines = [
        f"# 评测报告：{job.name}",
        "",
        "## 任务概览",
        f"- 数据集：{dataset_name}",
        f"- Agent：{agent_name}",
        f"- Agent 版本：{version_name}",
        f"- 任务状态：{job.status}",
        f"- 样本数：{len(results)}",
        f"- 通过率：{pass_rate}%",
        f"- 平均分：{average_score}",
        f"- 失败样本：{failed_count}",
        f"- 风险分布：低风险 {risk_summary.get('low', 0)}，中风险 {risk_summary.get('medium', 0)}，高风险 {risk_summary.get('high', 0)}",
        "",
        "## 样本结果摘要",
        "| 样本 | 状态 | 分数 | 风险 | 裁判摘要 |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for result in results[:20]:
        case = session.get(DatasetCase, result.dataset_case_id)
        summary = str(result.judge_output.get("summary") or "暂无裁判摘要").replace("\n", " ")
        lines.append(
            "| "
            f"{_markdown_cell(_case_title_for_report(case))} | "
            f"{result.status} | "
            f"{result.score} | "
            f"{result.risk_level} | "
            f"{_markdown_cell(summary)} |"
        )
    if len(results) > 20:
        lines.append("| 其余样本 | 已省略 | - | - | 本报告仅展示前 20 条样本，完整结果请查看评测任务详情。 |")
    lines.extend(
        [
            "",
            "## Worker 结论",
            _evaluation_report_conclusion(job, results),
        ]
    )
    return "\n".join(lines)


def _evaluation_report_conclusion(job: EvaluationJob, results: list[EvaluationCaseResult]) -> str:
    if not results:
        return "当前评测任务没有可用样本结果，请先确认数据集内已有样本，并重新创建或触发评测任务。"
    if job.failed_case_count > 0:
        return "本次评测存在失败样本，建议优先查看高风险或失败样本，并将修复后的行为纳入后续回归评测。"
    return "本次评测样本全部通过，可继续保留该数据集作为后续版本回归基线。"


def _case_title_for_report(case: DatasetCase | None) -> str:
    if case is None:
        return "未知样本"
    payload = case.input_payload or {}
    return str(payload.get("question") or payload.get("task") or payload.get("input") or case.id)


def _markdown_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ")[:180]


def _decimal_text(value) -> str:
    if value is None:
        return "未评估"
    return f"{value:.2f}"


def _decimal_percent(part: int, total: int) -> Decimal:
    if total == 0:
        return Decimal("0.00")
    return (Decimal(part) * Decimal("100") / Decimal(total)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _decimal_average(total_score: int, total: int) -> Decimal:
    if total == 0:
        return Decimal("0.00")
    return (Decimal(total_score) / Decimal(total)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _stable_id(prefix: str, *parts: str) -> str:
    raw = ":".join(parts)
    suffix = sha1(raw.encode("utf-8")).hexdigest()[:24]
    return f"{prefix}_{suffix}"
