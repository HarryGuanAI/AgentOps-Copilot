from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import os
from types import TracebackType
from typing import Any, Callable
from uuid import uuid4

import httpx

from agentops_client.utils import DEFAULT_MAX_STRING_LENGTH, redact_payload


class AgentOpsReportError(RuntimeError):
    pass


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _isoformat(value: datetime) -> str:
    return value.isoformat()


def _latency_ms(started_at: datetime, ended_at: datetime) -> int:
    return max(0, int((ended_at - started_at).total_seconds() * 1000))


def _failure_reason(exc: BaseException | None) -> str | None:
    if exc is None:
        return None
    return f"{exc.__class__.__name__}: {exc}"


def _response_status_code(response: Any) -> int:
    if isinstance(response, dict):
        return int(response.get("status_code", 200))
    return int(response.status_code)


def _response_body(response: Any) -> dict | None:
    if isinstance(response, dict):
        body = response.get("body", {})
        return body if isinstance(body, dict) else {"body": body}
    body = response.json()
    return body if isinstance(body, dict) else {"body": body}


@dataclass(slots=True)
class AgentOpsClient:
    endpoint: str
    api_key: str
    agent_name: str
    agent_type: str
    agent_version: str = "unknown"
    environment: str = "default"
    integration_type: str = "sdk"
    model_name: str | None = None
    prompt_hash: str | None = None
    config: dict = field(default_factory=dict)
    redact_keys: set[str] | None = None
    max_string_length: int = DEFAULT_MAX_STRING_LENGTH
    timeout_seconds: float = 3.0
    raise_report_errors: bool = False
    post: Callable[..., Any] | None = None
    last_response: dict | None = field(default=None, init=False)
    last_error: Exception | None = field(default=None, init=False)

    @classmethod
    def from_env(cls, environ: dict[str, str] | None = None, **overrides: Any) -> AgentOpsClient:
        env = os.environ if environ is None else environ
        required_names = [
            "AGENTOPS_ENDPOINT",
            "AGENTOPS_API_KEY",
            "AGENTOPS_AGENT_NAME",
            "AGENTOPS_AGENT_TYPE",
        ]
        missing_names = [name for name in required_names if not env.get(name)]
        if missing_names:
            joined_names = ", ".join(missing_names)
            raise ValueError(f"Missing required AgentOps environment variables: {joined_names}")

        values = {
            "endpoint": env["AGENTOPS_ENDPOINT"],
            "api_key": env["AGENTOPS_API_KEY"],
            "agent_name": env["AGENTOPS_AGENT_NAME"],
            "agent_type": env["AGENTOPS_AGENT_TYPE"],
            "agent_version": env.get("AGENTOPS_AGENT_VERSION", "unknown"),
            "environment": env.get("AGENTOPS_ENVIRONMENT", "default"),
        }
        if env.get("AGENTOPS_REDACT_KEYS"):
            values["redact_keys"] = {
                item.strip().lower()
                for item in env["AGENTOPS_REDACT_KEYS"].split(",")
                if item.strip()
            }
        if env.get("AGENTOPS_MAX_STRING_LENGTH"):
            values["max_string_length"] = int(env["AGENTOPS_MAX_STRING_LENGTH"])
        values.update(overrides)
        return cls(**values)

    def trace(
        self,
        *,
        user_input: str,
        trace_id: str | None = None,
        metadata: dict | None = None,
    ) -> TraceContext:
        return TraceContext(client=self, user_input=user_input, trace_id=trace_id, metadata=metadata or {})

    def submit_trace(self, payload: dict) -> dict | None:
        self.last_response = None
        self.last_error = None
        try:
            response = self._post(
                self.endpoint,
                headers={"X-AgentOps-Api-Key": self.api_key, "Content-Type": "application/json"},
                json=payload,
                timeout=self.timeout_seconds,
            )
            body = _response_body(response)
            status_code = _response_status_code(response)
            if status_code >= 400:
                raise AgentOpsReportError(f"AgentOps 上报失败：HTTP {status_code}")
            self.last_response = body
            return body
        except Exception as exc:
            self.last_error = exc
            if self.raise_report_errors:
                raise
            return None

    def close(self) -> None:
        return None

    def _post(self, url: str, *, headers: dict, json: dict, timeout: float) -> Any:
        if self.post is not None:
            return self.post(url, headers=headers, json=json, timeout=timeout)
        return httpx.post(url, headers=headers, json=json, timeout=timeout)


@dataclass(slots=True)
class TraceContext:
    client: AgentOpsClient
    user_input: str
    trace_id: str | None = None
    metadata: dict = field(default_factory=dict)
    started_at: datetime = field(default_factory=_utc_now, init=False)
    ended_at: datetime | None = field(default=None, init=False)
    spans: list[SpanContext] = field(default_factory=list, init=False)

    def __enter__(self) -> TraceContext:
        if self.trace_id is None:
            self.trace_id = f"trace_{uuid4().hex}"
        self.started_at = _utc_now()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        self.ended_at = _utc_now()
        payload = self._payload(exc)
        self.client.submit_trace(payload)
        return False

    def span(
        self,
        *,
        span_type: str,
        name: str,
        span_id: str | None = None,
        parent_span_id: str | None = None,
        input_payload: dict | None = None,
        output_payload: dict | None = None,
        metadata: dict | None = None,
    ) -> SpanContext:
        span = SpanContext(
            span_id=span_id or f"span_{uuid4().hex}",
            parent_span_id=parent_span_id,
            span_type=span_type,
            name=name,
            input_payload=input_payload or {},
            output_payload=output_payload or {},
            metadata=metadata or {},
        )
        self.spans.append(span)
        return span

    def _payload(self, exc: BaseException | None) -> dict:
        failure_reason = _failure_reason(exc)
        status = "failed" if exc is not None else "success"
        ended_at = self.ended_at or _utc_now()
        return {
            "run": {
                "trace_id": self.trace_id,
                "agent_name": self.client.agent_name,
                "agent_type": self.client.agent_type,
                "agent_version": self.client.agent_version,
                "environment": self.client.environment,
                "integration_type": self.client.integration_type,
                "model_name": self.client.model_name,
                "prompt_hash": self.client.prompt_hash,
                "config": self.client.config,
                "user_input": self.user_input,
                "status": status,
                "failure_reason": failure_reason,
                "started_at": _isoformat(self.started_at),
                "ended_at": _isoformat(ended_at),
                "latency_ms": _latency_ms(self.started_at, ended_at),
                "metadata": self.metadata,
            },
            "spans": [
                span.payload(
                    redact_keys=self.client.redact_keys,
                    max_string_length=self.client.max_string_length,
                )
                for span in self.spans
            ],
        }


@dataclass(slots=True)
class SpanContext:
    span_id: str
    parent_span_id: str | None
    span_type: str
    name: str
    input_payload: dict = field(default_factory=dict)
    output_payload: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    started_at: datetime = field(default_factory=_utc_now, init=False)
    ended_at: datetime | None = field(default=None, init=False)
    status: str = field(default="success", init=False)
    error_payload: dict | None = field(default=None, init=False)

    def __enter__(self) -> SpanContext:
        self.started_at = _utc_now()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        self.ended_at = _utc_now()
        if exc is not None:
            self.status = "failed"
            self.error_payload = {"type": exc.__class__.__name__, "message": str(exc)}
        return False

    def set_input(self, payload: dict) -> None:
        self.input_payload = payload

    def set_output(self, payload: dict) -> None:
        self.output_payload = payload

    def payload(
        self,
        *,
        redact_keys: set[str] | None = None,
        max_string_length: int = DEFAULT_MAX_STRING_LENGTH,
    ) -> dict:
        ended_at = self.ended_at or _utc_now()
        return {
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "span_type": self.span_type,
            "name": self.name,
            "status": self.status,
            "started_at": _isoformat(self.started_at),
            "ended_at": _isoformat(ended_at),
            "latency_ms": _latency_ms(self.started_at, ended_at),
            "input_payload": redact_payload(self.input_payload, redact_keys, max_string_length),
            "output_payload": redact_payload(self.output_payload, redact_keys, max_string_length),
            "error_payload": self.error_payload,
            "metadata": self.metadata,
        }
