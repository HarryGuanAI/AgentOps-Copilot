from dataclasses import dataclass


@dataclass(slots=True)
class AgentOpsClient:
    endpoint: str
    api_key: str
    timeout_seconds: float = 3.0

    def close(self) -> None:
        """预留资源释放入口，Phase 3 会接入真实 HTTP client。"""
        return None

