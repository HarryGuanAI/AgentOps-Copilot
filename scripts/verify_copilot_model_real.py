from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


DEFAULT_API_BASE_URL = "http://localhost/api/v1"
DEFAULT_RUN_ID = "demo_run_rag_shanghai_travel_hallucination"
DEFAULT_TIMEOUT_SECONDS = 120


def main() -> int:
    if not os.getenv("MODEL_API_KEY"):
        print("MODEL_API_KEY 未配置：请先在后端运行环境配置真实模型密钥并重启 backend。")
        print("示例：MODEL_API_BASE=https://api.openai.com MODEL_API_KEY=... COPILOT_MODEL=...")
        return 2

    api_base_url = os.getenv("AGENTOPS_VERIFY_API_BASE_URL", DEFAULT_API_BASE_URL).rstrip("/")
    run_id = os.getenv("AGENTOPS_VERIFY_RUN_ID", DEFAULT_RUN_ID)
    timeout_seconds = _read_timeout()
    request_body = json.dumps({"run_id": run_id, "diagnoser": "model_real"}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"{api_base_url}/copilot/run-diagnosis",
        data=request_body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            response_body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"model_real 验证失败：HTTP {exc.code}")
        print(_read_error_body(exc))
        return 2
    except urllib.error.URLError as exc:
        print(f"model_real 验证失败：无法连接 API 服务：{exc.reason}")
        return 2
    except TimeoutError:
        print(f"model_real 验证失败：请求超过 {timeout_seconds} 秒。")
        return 2
    except json.JSONDecodeError as exc:
        print(f"model_real 验证失败：API 响应不是合法 JSON：{exc}")
        return 2

    _print_success(response_body)
    return 0


def _read_timeout() -> int:
    raw_value = os.getenv("AGENTOPS_VERIFY_TIMEOUT_SECONDS")
    if not raw_value:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        timeout_seconds = int(raw_value)
    except ValueError:
        print(f"AGENTOPS_VERIFY_TIMEOUT_SECONDS={raw_value!r} 不是合法整数，已使用默认值 {DEFAULT_TIMEOUT_SECONDS}。")
        return DEFAULT_TIMEOUT_SECONDS
    return max(1, timeout_seconds)


def _read_error_body(exc: urllib.error.HTTPError) -> str:
    body = exc.read().decode("utf-8", errors="replace").strip()
    if not body:
        return "后端未返回错误详情。"
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        return body
    detail = parsed.get("detail") if isinstance(parsed, dict) else None
    return detail if isinstance(detail, str) else body


def _print_success(response_body: dict) -> None:
    evidence_refs = response_body.get("evidence_refs") or []
    suggested_actions = response_body.get("suggested_actions") or []
    first_action = suggested_actions[0] if suggested_actions else {}

    print("model_real 验证通过")
    print(f"Run: {response_body.get('run_id')}")
    print(f"Session: {response_body.get('session_id')}")
    print(f"Assistant Message: {response_body.get('assistant_message_id')}")
    print(f"诊断结论: {response_body.get('diagnosis_conclusion')}")
    print(f"证据引用数量: {len(evidence_refs)}")
    if first_action:
        print(
            "建议动作: "
            f"{first_action.get('action_type')} / {first_action.get('status')} / {first_action.get('action_id')}"
        )


if __name__ == "__main__":
    raise SystemExit(main())
