import os
import subprocess
import sys


def test_deepseek_evaluator_verify_script_exits_before_importing_model_client_when_key_is_missing() -> None:
    env = os.environ.copy()
    env.pop("MODEL_API_KEY", None)

    result = subprocess.run(
        [sys.executable, "scripts/verify_deepseek_evaluator.py"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "MODEL_API_KEY" in result.stdout
    assert "Traceback" not in result.stdout
    assert "Traceback" not in result.stderr
