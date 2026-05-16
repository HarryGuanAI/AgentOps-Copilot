from __future__ import annotations

import os
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
for path in (BACKEND_ROOT, PROJECT_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


DEFAULT_API_BASE = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-flash"
DEFAULT_TIMEOUT_SECONDS = 120
DEFAULT_MAX_RETRIES = 1


def main() -> int:
    api_key = os.getenv("MODEL_API_KEY")
    if not api_key:
        print("MODEL_API_KEY 未配置：请先在本地环境配置真实 DeepSeek 密钥。")
        print("示例：MODEL_API_BASE=https://api.deepseek.com MODEL_API_KEY=... EVALUATOR_MODEL=deepseek-v4-flash")
        return 2

    try:
        from app.modules.evaluations.model_evaluator import (
            OpenAICompatibleEvaluationModelClient,
            parse_model_evaluation_result,
        )
    except ImportError as exc:
        print(f"DeepSeek 评测模型验证失败：后端依赖未安装或不可用：{exc}")
        return 2

    client = OpenAICompatibleEvaluationModelClient(
        api_base=os.getenv("MODEL_API_BASE", DEFAULT_API_BASE),
        api_key=api_key,
        model=os.getenv("EVALUATOR_MODEL", DEFAULT_MODEL),
        timeout_seconds=_read_int_env("MODEL_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS),
        max_retries=_read_int_env("MODEL_MAX_RETRIES", DEFAULT_MAX_RETRIES),
    )

    try:
        raw_result = client.create_run_evaluation(_sample_prompt_payload())
        result = parse_model_evaluation_result(raw_result, fallback_evaluation_type="rag_run")
    except Exception as exc:
        print(f"DeepSeek 评测模型验证失败：{exc}")
        return 2

    print("DeepSeek 评测模型验证通过")
    print(f"evaluation_type: {result['evaluation_type']}")
    print(f"status: {result['status']}")
    print(f"score: {result['score']}")
    print(f"risk_level: {result['risk_level']}")
    print(f"metrics: {result['metrics']}")
    return 0


def _read_int_env(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if not raw_value:
        return default
    try:
        return max(0, int(raw_value))
    except ValueError:
        print(f"{name}={raw_value!r} 不是合法整数，已使用默认值 {default}。")
        return default


def _sample_prompt_payload() -> dict:
    return {
        "task": "run_evaluation",
        "output_language": "zh-CN",
        "guardrails": [
            "只能基于提供的 Run、Span 和 Evidence 评测。",
            "不得编造证据、制度条款、指标或业务事实。",
            "必须输出合法 JSON。",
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
            "run_id": "verify_deepseek_evaluator_sample",
            "trace_id": "verify-deepseek-evaluator-sample",
            "source": "sdk",
            "status": "success",
            "user_input": "员工去上海出差，住宿费每天最多能报销多少钱？需要哪些凭证？",
        },
        "spans": [
            {
                "span_id": "retrieval-1",
                "span_type": "retrieval",
                "name": "vector_search",
                "status": "success",
                "output_payload": {
                    "documents": [
                        {
                            "title": "差旅报销制度 第 5.1 节",
                            "content": "住宿报销需提供酒店发票和出差审批单。",
                        }
                    ]
                },
            },
            {
                "span_id": "generation-1",
                "span_type": "generation",
                "name": "answer_generation",
                "status": "success",
                "output_payload": {
                    "answer": "上海住宿费每天最高可报销 650 元，需要酒店发票和出差审批单。"
                },
            },
        ],
        "evidence": [
            {
                "evidence_id": "sample_evidence_unsupported_650",
                "evidence_type": "unsupported_claim",
                "title": "无证据金额结论",
                "summary": "上海住宿费每天最高可报销 650 元没有检索证据支持。",
                "payload": {"claim": "上海住宿费每天最高可报销 650 元", "risk": "high"},
            }
        ],
    }


if __name__ == "__main__":
    raise SystemExit(main())
