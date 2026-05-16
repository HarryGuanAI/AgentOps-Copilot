import os
import subprocess
import sys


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
