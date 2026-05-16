import os
import subprocess
import sys


def test_model_real_verify_script_exits_with_clear_message_without_api_key() -> None:
    env = os.environ.copy()
    env.pop("MODEL_API_KEY", None)
    env["AGENTOPS_VERIFY_API_BASE_URL"] = "http://127.0.0.1:1/api/v1"

    result = subprocess.run(
        [sys.executable, "scripts/verify_copilot_model_real.py"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "MODEL_API_KEY 未配置" in result.stdout
    assert "Traceback" not in result.stdout
    assert "Traceback" not in result.stderr
