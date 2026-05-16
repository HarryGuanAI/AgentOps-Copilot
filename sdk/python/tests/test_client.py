from __future__ import annotations

from datetime import datetime

import pytest

from agentops_client import AgentOpsClient


def test_client_trace_collects_spans_and_posts_ingestion_payload() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_request["url"] = url
        recorded_request["headers"] = headers
        recorded_request["json"] = json
        recorded_request["timeout"] = timeout
        return {"status_code": 202, "body": {"run_id": "ingest_run_test", "trace_id": json["run"]["trace_id"]}}

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="测试 RAG 助手",
        agent_type="rag",
        agent_version="v-test",
        environment="test",
        model_name="deepseek-chat",
        prompt_hash="prompt-test",
        post=fake_post,
    )

    with client.trace(user_input="请总结差旅报销凭证要求。", metadata={"request_id": "req-sdk-001"}) as trace:
        with trace.span(
            span_type="retrieval",
            name="vector_search",
            input_payload={"query": "差旅报销凭证"},
            metadata={"top_k": 4},
        ) as span:
            span.set_output({"doc_count": 2})

        with trace.span(span_type="generation", name="answer_generation") as span:
            span.set_input({"context_docs": 2})
            span.set_output({"answer": "需要发票和审批单。"})

    payload = recorded_request["json"]
    assert recorded_request["url"] == "https://agentops.example.com/api/v1/ingest/traces"
    assert recorded_request["headers"]["X-AgentOps-Api-Key"] == "test-api-key"
    assert recorded_request["timeout"] == 3.0
    assert payload["run"]["agent_name"] == "测试 RAG 助手"
    assert payload["run"]["agent_type"] == "rag"
    assert payload["run"]["agent_version"] == "v-test"
    assert payload["run"]["environment"] == "test"
    assert payload["run"]["model_name"] == "deepseek-chat"
    assert payload["run"]["prompt_hash"] == "prompt-test"
    assert payload["run"]["user_input"] == "请总结差旅报销凭证要求。"
    assert payload["run"]["status"] == "success"
    assert payload["run"]["metadata"]["request_id"] == "req-sdk-001"
    assert isinstance(datetime.fromisoformat(payload["run"]["started_at"]), datetime)
    assert isinstance(datetime.fromisoformat(payload["run"]["ended_at"]), datetime)
    assert payload["run"]["latency_ms"] >= 0
    assert [item["span_type"] for item in payload["spans"]] == ["retrieval", "generation"]
    assert payload["spans"][0]["status"] == "success"
    assert payload["spans"][0]["output_payload"] == {"doc_count": 2}
    assert payload["spans"][1]["input_payload"] == {"context_docs": 2}
    assert payload["spans"][1]["output_payload"] == {"answer": "需要发票和审批单。"}
    assert client.last_response == {"run_id": "ingest_run_test", "trace_id": payload["run"]["trace_id"]}
    assert client.last_error is None


def test_client_marks_trace_failed_when_span_raises_and_still_reports() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_request["json"] = json
        return {"status_code": 202, "body": {}}

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="测试流程 Agent",
        agent_type="workflow",
        agent_version="v-test",
        post=fake_post,
    )

    try:
        with client.trace(user_input="生成 8 折报价") as trace:
            with trace.span(span_type="tool_call", name="create_quote"):
                raise RuntimeError("审批服务不可用")
    except RuntimeError:
        pass
    else:
        raise AssertionError("业务异常必须继续抛给调用方")

    payload = recorded_request["json"]
    assert payload["run"]["status"] == "failed"
    assert payload["run"]["failure_reason"] == "RuntimeError: 审批服务不可用"
    assert payload["spans"][0]["status"] == "failed"
    assert payload["spans"][0]["error_payload"]["type"] == "RuntimeError"
    assert payload["spans"][0]["error_payload"]["message"] == "审批服务不可用"


def test_client_swallow_report_failure_by_default() -> None:
    def broken_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        raise TimeoutError("network timeout")

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="测试 RAG 助手",
        agent_type="rag",
        post=broken_post,
    )

    with client.trace(user_input="不会因为上报失败而中断") as trace:
        with trace.span(span_type="generation", name="answer"):
            pass

    assert isinstance(client.last_error, TimeoutError)
    assert client.last_response is None


def test_client_from_env_builds_client_from_agentops_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENTOPS_ENDPOINT", "https://agentops.example.com/api/v1/ingest/traces")
    monkeypatch.setenv("AGENTOPS_API_KEY", "env-api-key")
    monkeypatch.setenv("AGENTOPS_AGENT_NAME", "customer-support-agent")
    monkeypatch.setenv("AGENTOPS_AGENT_TYPE", "rag")
    monkeypatch.setenv("AGENTOPS_AGENT_VERSION", "2026.05.16")
    monkeypatch.setenv("AGENTOPS_ENVIRONMENT", "staging")

    client = AgentOpsClient.from_env()

    assert client.endpoint == "https://agentops.example.com/api/v1/ingest/traces"
    assert client.api_key == "env-api-key"
    assert client.agent_name == "customer-support-agent"
    assert client.agent_type == "rag"
    assert client.agent_version == "2026.05.16"
    assert client.environment == "staging"


def test_client_from_env_reports_missing_required_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [
        "AGENTOPS_ENDPOINT",
        "AGENTOPS_API_KEY",
        "AGENTOPS_AGENT_NAME",
        "AGENTOPS_AGENT_TYPE",
    ]:
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValueError, match="AGENTOPS_ENDPOINT, AGENTOPS_API_KEY, AGENTOPS_AGENT_NAME, AGENTOPS_AGENT_TYPE"):
        AgentOpsClient.from_env()


def test_client_redacts_sensitive_span_input_and_output_by_default() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_request["json"] = json
        return {"status_code": 202, "body": {}}

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="redaction-agent",
        agent_type="workflow",
        post=fake_post,
    )

    with client.trace(user_input="handle sensitive request") as trace:
        with trace.span(
            span_type="tool_call",
            name="call_private_api",
            input_payload={
                "username": "alice",
                "password": "plain-password",
                "nested": {"token": "token-value", "Authorization": "Bearer secret-token"},
            },
            output_payload={
                "result": "ok",
                "api_key": "api-key-value",
                "items": [{"secret": "secret-value"}],
            },
        ):
            pass

    span_payload = recorded_request["json"]["spans"][0]
    assert span_payload["input_payload"] == {
        "username": "alice",
        "password": "***",
        "nested": {"token": "***", "Authorization": "***"},
    }
    assert span_payload["output_payload"] == {
        "result": "ok",
        "api_key": "***",
        "items": [{"secret": "***"}],
    }


def test_client_truncates_long_span_strings_by_default() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_request["json"] = json
        return {"status_code": 202, "body": {}}

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="payload-agent",
        agent_type="rag",
        post=fake_post,
    )
    long_context = "A" * 9000

    with client.trace(user_input="summarize long context") as trace:
        with trace.span(
            span_type="retrieval",
            name="vector_search",
            input_payload={"query": "policy"},
            output_payload={"documents": [{"content": long_context}]},
        ):
            pass

    content = recorded_request["json"]["spans"][0]["output_payload"]["documents"][0]["content"]
    assert len(content) == 8192
    assert content.endswith("...[truncated]")
    assert content.startswith("A" * 32)


def test_client_allows_custom_redact_keys_and_max_string_length() -> None:
    recorded_request = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_request["json"] = json
        return {"status_code": 202, "body": {}}

    client = AgentOpsClient(
        endpoint="https://agentops.example.com/api/v1/ingest/traces",
        api_key="test-api-key",
        agent_name="configured-agent",
        agent_type="workflow",
        redact_keys={"customer_id", "session_cookie"},
        max_string_length=32,
        post=fake_post,
    )

    with client.trace(user_input="handle configured payload") as trace:
        with trace.span(
            span_type="tool_call",
            name="call_crm",
            input_payload={"customer_id": "cust-001", "password": "not-redacted-by-custom-set"},
            output_payload={"session_cookie": "cookie-value", "notes": "B" * 80},
        ):
            pass

    span_payload = recorded_request["json"]["spans"][0]
    assert span_payload["input_payload"]["customer_id"] == "***"
    assert span_payload["input_payload"]["password"] == "not-redacted-by-custom-set"
    assert span_payload["output_payload"]["session_cookie"] == "***"
    assert len(span_payload["output_payload"]["notes"]) == 32
    assert span_payload["output_payload"]["notes"].endswith("...[truncated]")


def test_client_from_env_reads_optional_redaction_and_truncation_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AGENTOPS_ENDPOINT", "https://agentops.example.com/api/v1/ingest/traces")
    monkeypatch.setenv("AGENTOPS_API_KEY", "env-api-key")
    monkeypatch.setenv("AGENTOPS_AGENT_NAME", "customer-support-agent")
    monkeypatch.setenv("AGENTOPS_AGENT_TYPE", "rag")
    monkeypatch.setenv("AGENTOPS_REDACT_KEYS", "customer_id, session_cookie")
    monkeypatch.setenv("AGENTOPS_MAX_STRING_LENGTH", "64")

    client = AgentOpsClient.from_env()

    assert client.redact_keys == {"customer_id", "session_cookie"}
    assert client.max_string_length == 64
