import os
import subprocess
import sys

from agentops_client import AgentOpsClient
from scripts import verify_sdk_ingest


def test_sdk_ingest_verify_script_exits_with_clear_message_when_api_is_unreachable() -> None:
    env = os.environ.copy()
    env["AGENTOPS_VERIFY_API_BASE_URL"] = "http://127.0.0.1:1/api/v1"
    env["AGENTOPS_API_KEY"] = "change-me"

    result = subprocess.run(
        [sys.executable, "scripts/verify_sdk_ingest.py"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "SDK Ingestion 验证失败" in result.stdout
    assert "Traceback" not in result.stdout
    assert "Traceback" not in result.stderr


def test_sdk_ingest_verify_script_from_env_reports_missing_environment() -> None:
    env = os.environ.copy()
    env["AGENTOPS_VERIFY_USE_FROM_ENV"] = "true"
    for name in [
        "AGENTOPS_ENDPOINT",
        "AGENTOPS_API_KEY",
        "AGENTOPS_AGENT_NAME",
        "AGENTOPS_AGENT_TYPE",
    ]:
        env.pop(name, None)

    result = subprocess.run(
        [sys.executable, "scripts/verify_sdk_ingest.py"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "SDK Ingestion 验证失败：from_env 配置不完整" in result.stdout
    assert "AGENTOPS_ENDPOINT" in result.stdout
    assert "Traceback" not in result.stdout
    assert "Traceback" not in result.stderr


def test_sdk_ingest_verify_script_from_env_payload_is_sanitized_and_truncated(monkeypatch) -> None:
    recorded_payload = {}

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float) -> dict:
        recorded_payload["json"] = json
        return {"status_code": 202, "body": {"trace_id": json["run"]["trace_id"]}}

    class AgentOpsClientFactory:
        def __init__(self, **kwargs):
            self._client = AgentOpsClient(**kwargs, post=fake_post)

        @classmethod
        def from_env(cls, **overrides):
            return AgentOpsClient.from_env(post=fake_post, **overrides)

        def __getattr__(self, name):
            return getattr(self._client, name)

    monkeypatch.setattr(verify_sdk_ingest, "AgentOpsClient", AgentOpsClientFactory)
    monkeypatch.setattr(
        verify_sdk_ingest,
        "_find_run",
        lambda api_base_url, trace_id, timeout_seconds: {
            "id": "run_test",
            "trace_id": trace_id,
            "agent": {"name": "SDK Env Agent", "agent_type": "rag"},
            "status": "success",
        },
    )
    monkeypatch.setattr(verify_sdk_ingest, "_get_json", lambda url, timeout_seconds: [{"span_id": "span_test"}] * 2)
    monkeypatch.setenv("AGENTOPS_VERIFY_USE_FROM_ENV", "true")
    monkeypatch.setenv("AGENTOPS_ENDPOINT", "https://agentops.example.com/api/v1/ingest/traces")
    monkeypatch.setenv("AGENTOPS_API_KEY", "env-api-key")
    monkeypatch.setenv("AGENTOPS_AGENT_NAME", "SDK Env Agent")
    monkeypatch.setenv("AGENTOPS_AGENT_TYPE", "rag")
    monkeypatch.setenv("AGENTOPS_REDACT_KEYS", "password,token,api_key,secret,authorization,customer_id")
    monkeypatch.setenv("AGENTOPS_MAX_STRING_LENGTH", "64")

    exit_code = verify_sdk_ingest.main()

    assert exit_code == 0
    spans = recorded_payload["json"]["spans"]
    retrieval_output = spans[0]["output_payload"]
    generation_input = spans[1]["input_payload"]
    assert retrieval_output["preview_docs"][0]["customer_id"] == "***"
    assert retrieval_output["preview_docs"][0]["content"].endswith("...[truncated]")
    assert len(retrieval_output["preview_docs"][0]["content"]) == 64
    assert generation_input["headers"]["authorization"] == "***"
