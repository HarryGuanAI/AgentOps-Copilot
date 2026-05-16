from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SDK_ROOT = REPO_ROOT / "sdk" / "python"
if str(SDK_ROOT) not in sys.path:
    sys.path.insert(0, str(SDK_ROOT))

from agentops_client import AgentOpsClient  # noqa: E402


DEFAULT_API_BASE_URL = "http://localhost/api/v1"
DEFAULT_API_KEY = "change-me"
DEFAULT_TIMEOUT_SECONDS = 10


def main() -> int:
    api_base_url = os.getenv("AGENTOPS_VERIFY_API_BASE_URL", DEFAULT_API_BASE_URL).rstrip("/")
    api_key = os.getenv("AGENTOPS_API_KEY", DEFAULT_API_KEY)
    timeout_seconds = _read_timeout()
    trace_id = os.getenv("AGENTOPS_VERIFY_TRACE_ID", "sdk_verify_trace_manual_ingest")
    user_input = "SDK 验证：请记录一次 Trace Ingestion 手动上报。"

    client = AgentOpsClient(
        endpoint=f"{api_base_url}/ingest/traces",
        api_key=api_key,
        agent_name=os.getenv("AGENTOPS_VERIFY_AGENT_NAME", "SDK 验证 RAG 助手"),
        agent_type=os.getenv("AGENTOPS_VERIFY_AGENT_TYPE", "rag"),
        agent_version=os.getenv("AGENTOPS_VERIFY_AGENT_VERSION", "sdk-verify-v1"),
        environment=os.getenv("AGENTOPS_VERIFY_ENVIRONMENT", "sdk_verify"),
        model_name=os.getenv("AGENTOPS_VERIFY_MODEL_NAME", "deepseek-chat"),
        prompt_hash=os.getenv("AGENTOPS_VERIFY_PROMPT_HASH", "sdk-verify-prompt"),
        timeout_seconds=timeout_seconds,
    )

    with client.trace(user_input=user_input, trace_id=trace_id, metadata={"source": "verify_sdk_ingest"}) as trace:
        with trace.span(
            span_type="retrieval",
            name="verify_vector_search",
            input_payload={"query": "Trace Ingestion SDK 验证"},
        ) as span:
            span.set_output({"doc_count": 2})

        with trace.span(span_type="generation", name="verify_answer_generation") as span:
            span.set_input({"context_docs": 2})
            span.set_output({"answer": "SDK 已生成测试 Trace，并准备上报到 AgentOps Copilot。"})

    if client.last_error is not None:
        print(f"SDK Ingestion 验证失败：无法上报 Trace：{client.last_error}")
        return 2

    try:
        run = _find_run(api_base_url, trace_id, timeout_seconds)
        spans = _get_json(f"{api_base_url}/runs/{run['id']}/spans", timeout_seconds)
    except Exception as exc:
        print(f"SDK Ingestion 验证失败：Trace 已上报，但查询 Runs API 失败：{exc}")
        return 2

    span_count = len(spans) if isinstance(spans, list) else 0
    if span_count < 2:
        print(f"SDK Ingestion 验证失败：Run 已查询到，但 Span 数量不足：{span_count}")
        return 2

    print("SDK Ingestion 验证通过")
    print(f"Trace ID: {trace_id}")
    print(f"Run ID: {run['id']}")
    print(f"Agent: {run['agent']['name']} / {run['agent']['agent_type']}")
    print(f"Status: {run['status']}")
    print(f"Span 数量: {span_count}")
    return 0


def _find_run(api_base_url: str, trace_id: str, timeout_seconds: int) -> dict:
    query = urllib.parse.urlencode({"search": trace_id, "page_size": 5})
    data = _get_json(f"{api_base_url}/runs?{query}", timeout_seconds)
    if not isinstance(data, dict):
        raise RuntimeError("Runs API 响应不是 JSON 对象")
    items = data.get("items")
    if not isinstance(items, list):
        raise RuntimeError("Runs API 响应缺少 items")
    for item in items:
        if item.get("trace_id") == trace_id:
            return item
    raise RuntimeError(f"未查询到 trace_id={trace_id} 的 Run")


def _get_json(url: str, timeout_seconds: int):
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc


def _read_timeout() -> int:
    raw_value = os.getenv("AGENTOPS_VERIFY_TIMEOUT_SECONDS")
    if not raw_value:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        return max(1, int(raw_value))
    except ValueError:
        print(f"AGENTOPS_VERIFY_TIMEOUT_SECONDS={raw_value!r} 不是合法整数，已使用默认值 {DEFAULT_TIMEOUT_SECONDS}。")
        return DEFAULT_TIMEOUT_SECONDS


if __name__ == "__main__":
    raise SystemExit(main())
