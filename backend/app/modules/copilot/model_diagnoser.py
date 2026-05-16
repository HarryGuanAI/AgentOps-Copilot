from dataclasses import dataclass
import json
from typing import Protocol

import httpx

from app.core.config import settings
from app.modules.copilot.context_builder import RunDiagnosisContext
from app.modules.copilot.rule_diagnoser import RuleDiagnosisDraft
from app.modules.copilot.schemas import EvidenceRef


class RunDiagnoser(Protocol):
    def __call__(self, context: RunDiagnosisContext) -> RuleDiagnosisDraft: ...


class CopilotModelClient(Protocol):
    def create_run_diagnosis(self, prompt_payload: dict) -> dict: ...


@dataclass(slots=True)
class ModelDiagnosisResult:
    diagnosis_conclusion: str
    evidence_refs: list[EvidenceRef]
    business_risks: list[str]
    optimization_suggestions: list[str]


class ModelDiagnosisError(ValueError):
    pass


class OpenAICompatibleCopilotModelClient:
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

    def create_run_diagnosis(self, prompt_payload: dict) -> dict:
        if not self.api_key:
            raise ModelDiagnosisError("Copilot 模型未配置 MODEL_API_KEY。")

        request_payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是 AgentOps Copilot 的诊断模型。请只基于用户提供的 JSON 上下文输出 JSON 对象，"
                        "不要输出 Markdown，不要编造证据。"
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(prompt_payload, ensure_ascii=False),
                },
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }

        response_body = self._post_with_retries(
            f"{self.api_base}/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=request_payload,
            timeout=self.timeout_seconds,
        )
        return self._extract_json_object(response_body)

    def _post_with_retries(self, url: str, *, headers: dict, json: dict, timeout: int) -> dict:
        last_error: ModelDiagnosisError | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._post(url, headers=headers, json=json, timeout=timeout)
                status_code = response["status_code"] if isinstance(response, dict) else response.status_code
                body = response["body"] if isinstance(response, dict) else response.json()
                if status_code >= 400:
                    raise ModelDiagnosisError(f"{_provider_error_type(status_code)}：模型服务返回 HTTP {status_code}。")
                return body
            except (httpx.TimeoutException, TimeoutError) as exc:
                last_error = ModelDiagnosisError("timeout：Copilot 模型调用超时。")
                if attempt >= self.max_retries:
                    raise last_error from exc
            except httpx.HTTPError as exc:
                last_error = ModelDiagnosisError(f"provider_error：Copilot 模型调用失败：{exc.__class__.__name__}。")
                if attempt >= self.max_retries:
                    raise last_error from exc
        raise last_error or ModelDiagnosisError("provider_error：Copilot 模型调用失败。")

    def _extract_json_object(self, response_body: dict) -> dict:
        try:
            content = response_body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelDiagnosisError("invalid_response：模型响应缺少 choices[0].message.content。") from exc
        if not isinstance(content, str):
            raise ModelDiagnosisError("invalid_response：模型响应 content 不是字符串。")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ModelDiagnosisError("invalid_response：模型输出不是合法 JSON。") from exc
        if not isinstance(parsed, dict):
            raise ModelDiagnosisError("invalid_response：模型输出必须是 JSON 对象。")
        return parsed

    @staticmethod
    def _httpx_post(url: str, *, headers: dict, json: dict, timeout: int) -> httpx.Response:
        return httpx.post(url, headers=headers, json=json, timeout=timeout)


class FakeCopilotModelClient:
    def create_run_diagnosis(self, prompt_payload: dict) -> dict:
        unsupported_refs = [
            _model_evidence_ref(item)
            for item in prompt_payload["evidence"]
            if item["evidence_type"] == "unsupported_claim"
        ]
        retrieved_refs = [
            _model_evidence_ref(item)
            for item in prompt_payload["evidence"]
            if item["evidence_type"] == "retrieved_doc"
        ][:2]
        evaluation = prompt_payload["evaluation"]
        metrics = evaluation["metrics"]
        unsupported_text = "；".join(item["summary"] for item in unsupported_refs) or "存在关键结论缺少证据支持。"
        evidence_refs = [
            *unsupported_refs,
            *retrieved_refs,
            {
                "evidence_type": "evaluation_metric",
                "title": "Evaluation 指标",
                "summary": (
                    f"overall_score={evaluation['overall_score']}，risk_level={evaluation['risk_level']}，"
                    f"hallucination_risk={metrics.get('hallucination_risk')}，groundedness={metrics.get('groundedness')}，"
                    f"citation_coverage={metrics.get('citation_coverage')}。"
                ),
                "source_id": evaluation["evaluation_id"],
            },
        ]
        return {
            "diagnosis_conclusion": (
                "模型诊断草稿：本次运行属于高风险回答，核心问题是模型给出了未被证据支持的金额结论。"
                f"{unsupported_text} 当前幻觉风险为 {metrics.get('hallucination_risk')}。"
            ),
            "evidence_refs": evidence_refs,
            "business_risks": [
                "报销金额被错误放大或错误引用，可能导致员工按错误标准提交费用，增加财务审核和合规风险。",
                "用户可能误以为上海住宿上限已有制度依据，后续流程会继续传播该错误结论。",
            ],
            "optimization_suggestions": [
                "模型诊断草稿建议：先保持规则版证据边界，再接入真实模型生成更细粒度的修复说明。",
                "Prompt 中增加约束：金额、比例、期限等政策数值必须有明确证据来源；缺少来源时应拒答或提示人工确认。",
                "引用校验阶段对金额类结论执行强校验，无引用的金额结论应从回答中移除或标记为高风险。",
            ],
        }


def diagnose_run_with_fake_model(context: RunDiagnosisContext) -> RuleDiagnosisDraft:
    return diagnose_run_with_model_client(context, FakeCopilotModelClient())


def diagnose_run_with_real_model(context: RunDiagnosisContext) -> RuleDiagnosisDraft:
    client = OpenAICompatibleCopilotModelClient(
        api_base=settings.MODEL_API_BASE,
        api_key=settings.MODEL_API_KEY,
        model=settings.COPILOT_MODEL,
        timeout_seconds=settings.MODEL_TIMEOUT_SECONDS,
        max_retries=settings.MODEL_MAX_RETRIES,
    )
    return diagnose_run_with_model_client(context, client)


def diagnose_run_with_model_client(context: RunDiagnosisContext, client: CopilotModelClient) -> RuleDiagnosisDraft:
    prompt_payload = build_model_diagnosis_prompt_payload(context)
    model_result = parse_model_diagnosis_result(client.create_run_diagnosis(prompt_payload))
    return RuleDiagnosisDraft(
        diagnosis_conclusion=model_result.diagnosis_conclusion,
        evidence_refs=model_result.evidence_refs,
        business_risks=model_result.business_risks,
        optimization_suggestions=model_result.optimization_suggestions,
    )


def build_model_diagnosis_prompt_payload(context: RunDiagnosisContext) -> dict:
    return {
        "task": "run_diagnosis",
        "output_language": "zh-CN",
        "guardrails": [
            "只能基于提供的 Run、Span、Evidence 和 Evaluation 进行诊断。",
            "不得编造证据、制度条款、指标或业务事实。",
            "所有金额、比例、期限等政策数值必须能被 evidence_refs 支撑。",
            "如果证据不足，必须明确指出证据缺口。",
        ],
        "required_output_schema": {
            "diagnosis_conclusion": "string",
            "evidence_refs": [
                {
                    "evidence_type": "string",
                    "title": "string",
                    "summary": "string",
                    "source_id": "string|null",
                }
            ],
            "business_risks": ["string"],
            "optimization_suggestions": ["string"],
        },
        "run": {
            "run_id": context.run_id,
            "trace_id": context.trace_id,
            "agent_name": context.agent.name,
            "agent_type": context.agent.agent_type,
            "agent_version": context.version.version if context.version else None,
            "user_input": context.user_input,
            "generation_answer": context.generation_answer,
        },
        "spans": [
            {
                "span_id": span.span_id,
                "span_type": span.span_type,
                "name": span.name,
                "status": span.status,
                "latency_ms": span.latency_ms,
                "input_payload": span.input_payload,
                "output_payload": span.output_payload,
                "error_payload": span.error_payload,
            }
            for span in context.spans
        ],
        "evidence": [_context_evidence_item(item) for item in context.evidence],
        "evaluation": {
            "evaluation_id": context.evaluation.id,
            "overall_score": context.evaluation_score,
            "risk_level": context.risk_level,
            "metrics": context.metrics,
            "judge_output": context.evaluation.judge_output,
            "suggestions": context.evaluation.suggestions,
        },
    }


def parse_model_diagnosis_result(raw_result: dict) -> ModelDiagnosisResult:
    if not isinstance(raw_result, dict):
        raise ModelDiagnosisError("模型诊断输出不符合结构要求：结果必须是对象。")

    diagnosis_conclusion = raw_result.get("diagnosis_conclusion")
    evidence_refs = raw_result.get("evidence_refs")
    business_risks = raw_result.get("business_risks")
    optimization_suggestions = raw_result.get("optimization_suggestions")
    if not isinstance(diagnosis_conclusion, str) or not diagnosis_conclusion.strip():
        raise ModelDiagnosisError("模型诊断输出不符合结构要求：缺少诊断结论。")
    if not isinstance(evidence_refs, list) or not evidence_refs:
        raise ModelDiagnosisError("模型诊断输出不符合结构要求：缺少证据引用。")
    if not _is_string_list(business_risks):
        raise ModelDiagnosisError("模型诊断输出不符合结构要求：缺少业务风险。")
    if not _is_string_list(optimization_suggestions):
        raise ModelDiagnosisError("模型诊断输出不符合结构要求：缺少优化建议。")

    try:
        parsed_refs = [EvidenceRef.model_validate(item) for item in evidence_refs]
    except Exception as exc:
        raise ModelDiagnosisError("模型诊断输出不符合结构要求：证据引用格式错误。") from exc

    return ModelDiagnosisResult(
        diagnosis_conclusion=diagnosis_conclusion,
        evidence_refs=parsed_refs,
        business_risks=business_risks,
        optimization_suggestions=optimization_suggestions,
    )


def _context_evidence_item(item) -> dict:
    return {
        "evidence_id": item.id,
        "evidence_type": item.evidence_type,
        "title": item.title,
        "summary": item.summary or item.title,
        "payload": item.payload,
    }


def _model_evidence_ref(item: dict) -> dict:
    return {
        "evidence_type": item["evidence_type"],
        "title": item["title"],
        "summary": item["summary"],
        "source_id": item["evidence_id"],
    }


def _is_string_list(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(item, str) and item.strip() for item in value)


def _provider_error_type(status_code: int) -> str:
    if status_code in {401, 403}:
        return "auth_error"
    if status_code == 429:
        return "rate_limit"
    if 400 <= status_code < 500:
        return "invalid_request"
    return "provider_error"
