from __future__ import annotations

import json
from typing import Any, Protocol

import httpx

from app.core.config import settings
from app.modules.runs.models import Run, RunEvidence, Span


class EvaluationModelClient(Protocol):
    def create_run_evaluation(self, prompt_payload: dict) -> dict: ...


class ModelEvaluationError(ValueError):
    pass


class OpenAICompatibleEvaluationModelClient:
    def __init__(
        self,
        api_base: str,
        api_key: str,
        model: str,
        timeout_seconds: int,
        max_retries: int,
        post=None,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._post = post or self._httpx_post

    def create_run_evaluation(self, prompt_payload: dict) -> dict:
        if not self.api_key:
            raise ModelEvaluationError("评测模型未配置 MODEL_API_KEY。")

        request_payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是 AgentOps Copilot 的评测模型。请只基于用户提供的 JSON 上下文输出合法 JSON 对象，"
                        "不要输出 Markdown，不要编造证据、制度条款、指标或业务事实。"
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(prompt_payload, ensure_ascii=False),
                },
            ],
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }

        response_body = self._post_with_retries(
            f"{self.api_base}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=request_payload,
            timeout=self.timeout_seconds,
        )
        return self._extract_json_object(response_body)

    def _post_with_retries(self, url: str, *, headers: dict, json: dict, timeout: int) -> dict:
        last_error: ModelEvaluationError | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._post(url, headers=headers, json=json, timeout=timeout)
                status_code = response["status_code"] if isinstance(response, dict) else response.status_code
                body = response["body"] if isinstance(response, dict) else response.json()
                if status_code >= 400:
                    raise ModelEvaluationError(f"{_provider_error_type(status_code)}：模型服务返回 HTTP {status_code}。")
                return body
            except (httpx.TimeoutException, TimeoutError) as exc:
                last_error = ModelEvaluationError("timeout：评测模型调用超时。")
                if attempt >= self.max_retries:
                    raise last_error from exc
            except httpx.HTTPError as exc:
                last_error = ModelEvaluationError(f"provider_error：评测模型调用失败：{exc.__class__.__name__}。")
                if attempt >= self.max_retries:
                    raise last_error from exc
        raise last_error or ModelEvaluationError("provider_error：评测模型调用失败。")

    def _extract_json_object(self, response_body: dict) -> dict:
        try:
            content = response_body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelEvaluationError("invalid_response：模型响应缺少 choices[0].message.content。") from exc
        if not isinstance(content, str) or not content.strip():
            raise ModelEvaluationError("invalid_response：模型响应 content 不是有效字符串。")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ModelEvaluationError("invalid_response：模型输出不是合法 JSON。") from exc
        if not isinstance(parsed, dict):
            raise ModelEvaluationError("invalid_response：模型输出必须是 JSON 对象。")
        return parsed

    @staticmethod
    def _httpx_post(url: str, *, headers: dict, json: dict, timeout: int) -> httpx.Response:
        return httpx.post(url, headers=headers, json=json, timeout=timeout)


def evaluate_run_with_real_model(run: Run, spans: list[Span], evidence: list[RunEvidence]) -> dict:
    client = OpenAICompatibleEvaluationModelClient(
        api_base=settings.MODEL_API_BASE,
        api_key=settings.MODEL_API_KEY,
        model=settings.EVALUATOR_MODEL,
        timeout_seconds=settings.MODEL_TIMEOUT_SECONDS,
        max_retries=settings.MODEL_MAX_RETRIES,
    )
    prompt_payload = build_run_evaluation_prompt_payload(run, spans, evidence)
    raw_result = client.create_run_evaluation(prompt_payload)
    return parse_model_evaluation_result(raw_result, fallback_evaluation_type=_fallback_evaluation_type(run))


def build_run_evaluation_prompt_payload(run: Run, spans: list[Span], evidence: list[RunEvidence]) -> dict:
    return {
        "task": "run_evaluation",
        "output_language": "zh-CN",
        "guardrails": [
            "只能基于提供的 Run、Span 和 Evidence 评测。",
            "不得编造证据、制度条款、指标或业务事实。",
            "金额、比例、期限等政策数字必须能被 evidence 支撑；缺少证据时应提高风险。",
            "必须输出合法 JSON，且字段必须符合 required_output_schema。",
        ],
        "required_output_schema": {
            "evaluation_type": "string",
            "status": "success|warning|failed",
            "score": "integer 0-100",
            "risk_level": "low|medium|high",
            "metrics": "object with integer scores 0-100",
            "judge_output": {"summary": "string"},
            "suggestions": "object",
        },
        "run": {
            "run_id": run.id,
            "trace_id": run.trace_id,
            "source": run.source,
            "status": run.status,
            "failure_reason": run.failure_reason,
            "user_input": run.user_input,
            "input_summary": run.input_summary,
            "latency_ms": run.latency_ms,
            "metadata": run.metadata_,
        },
        "spans": [
            {
                "span_id": span.span_id,
                "parent_span_id": span.parent_span_id,
                "span_type": span.span_type,
                "name": span.name,
                "status": span.status,
                "latency_ms": span.latency_ms,
                "input_payload": span.input_payload,
                "output_payload": span.output_payload,
                "error_payload": span.error_payload,
                "metadata": span.metadata_,
            }
            for span in spans
        ],
        "evidence": [
            {
                "evidence_id": item.id,
                "evidence_type": item.evidence_type,
                "title": item.title,
                "summary": item.summary,
                "payload": item.payload,
            }
            for item in evidence
        ],
    }


def parse_model_evaluation_result(raw_result: dict, *, fallback_evaluation_type: str) -> dict:
    if not isinstance(raw_result, dict):
        raise ModelEvaluationError("模型评测输出不符合结构要求：结果必须是对象。")

    evaluation_type = raw_result.get("evaluation_type") or fallback_evaluation_type
    status = raw_result.get("status")
    score = _parse_score(raw_result.get("score"), "score")
    risk_level = raw_result.get("risk_level")
    metrics = raw_result.get("metrics")
    judge_output = raw_result.get("judge_output")
    suggestions = raw_result.get("suggestions")

    if not isinstance(evaluation_type, str) or not evaluation_type.strip():
        raise ModelEvaluationError("模型评测输出不符合结构要求：缺少 evaluation_type。")
    if status not in {"success", "warning", "failed"}:
        raise ModelEvaluationError("模型评测输出不符合结构要求：status 必须是 success、warning 或 failed。")
    if risk_level not in {"low", "medium", "high"}:
        raise ModelEvaluationError("模型评测输出不符合结构要求：risk_level 必须是 low、medium 或 high。")
    if not isinstance(metrics, dict) or not metrics:
        raise ModelEvaluationError("模型评测输出不符合结构要求：缺少 metrics。")
    parsed_metrics = {str(key): _parse_score(value, f"metrics.{key}") for key, value in metrics.items()}
    if not isinstance(judge_output, dict) or not judge_output:
        raise ModelEvaluationError("模型评测输出不符合结构要求：缺少 judge_output。")
    if not isinstance(suggestions, dict):
        raise ModelEvaluationError("模型评测输出不符合结构要求：suggestions 必须是对象。")

    return {
        "evaluation_type": evaluation_type.strip(),
        "status": status,
        "score": score,
        "risk_level": risk_level,
        "metrics": parsed_metrics,
        "judge_output": judge_output,
        "suggestions": suggestions,
    }


def _parse_score(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ModelEvaluationError(f"模型评测输出不符合结构要求：{field_name} 必须是 0-100 的数字。")
    score = int(value)
    if score != value and not (isinstance(value, float) and value.is_integer()):
        raise ModelEvaluationError(f"模型评测输出不符合结构要求：{field_name} 必须是整数。")
    if score < 0 or score > 100:
        raise ModelEvaluationError(f"模型评测输出不符合结构要求：{field_name} 必须在 0-100 之间。")
    return score


def _fallback_evaluation_type(run: Run) -> str:
    return "rag_run" if run.source == "sdk" else f"{run.source}_run"


def _provider_error_type(status_code: int) -> str:
    if status_code in {401, 403}:
        return "auth_error"
    if status_code == 429:
        return "rate_limit"
    if 400 <= status_code < 500:
        return "invalid_request"
    return "provider_error"
