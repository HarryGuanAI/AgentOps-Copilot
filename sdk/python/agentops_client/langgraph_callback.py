from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agentops_client.client import AgentOpsClient, SpanContext, TraceContext


@dataclass(slots=True)
class AgentOpsLangGraphCallback:
    """Lightweight LangGraph workflow callback for reporting workflow spans."""

    client: AgentOpsClient
    user_input: str
    trace_id: str | None = None
    metadata: dict | None = None
    _trace: TraceContext | None = field(default=None, init=False)
    _active_spans: dict[tuple[str, str], SpanContext] = field(default_factory=dict, init=False)
    _previous_integration_type: str | None = field(default=None, init=False)

    @classmethod
    def from_env(
        cls,
        *,
        user_input: str,
        trace_id: str | None = None,
        metadata: dict | None = None,
        **client_overrides: Any,
    ) -> AgentOpsLangGraphCallback:
        client = AgentOpsClient.from_env(**client_overrides)
        return cls(client=client, user_input=user_input, trace_id=trace_id, metadata=metadata)

    def start_run(self) -> AgentOpsLangGraphCallback:
        if self._trace is not None:
            return self
        self._previous_integration_type = self.client.integration_type
        self.client.integration_type = "langgraph_callback"
        self._trace = self.client.trace(
            user_input=self.user_input,
            trace_id=self.trace_id,
            metadata=self.metadata or {},
        )
        self._trace.__enter__()
        return self

    def end_run(self, error: BaseException | None = None) -> None:
        trace = self._require_trace()
        for key in list(self._active_spans):
            span = self._active_spans.pop(key)
            span.__exit__(None, None, None)
        trace.__exit__(type(error) if error is not None else None, error, None)
        self._trace = None
        if self._previous_integration_type is not None:
            self.client.integration_type = self._previous_integration_type
            self._previous_integration_type = None

    def on_node_start(
        self,
        name: str,
        *,
        input_payload: dict | None = None,
        metadata: dict | None = None,
    ) -> None:
        self._start_span("workflow_node", name, input_payload=input_payload, metadata=metadata)

    def on_node_end(self, name: str, *, output_payload: dict | None = None) -> None:
        self._end_span("workflow_node", name, output_payload=output_payload)

    def on_node_error(self, name: str, error: BaseException) -> BaseException:
        self._error_span("workflow_node", name, error)
        return error

    def on_tool_start(
        self,
        name: str,
        *,
        input_payload: dict | None = None,
        metadata: dict | None = None,
    ) -> None:
        self._start_span("tool_call", name, input_payload=input_payload, metadata=metadata)

    def on_tool_end(self, name: str, *, output_payload: dict | None = None) -> None:
        self._end_span("tool_call", name, output_payload=output_payload)

    def on_tool_error(self, name: str, error: BaseException) -> BaseException:
        self._error_span("tool_call", name, error)
        return error

    def on_approval_start(
        self,
        name: str,
        *,
        input_payload: dict | None = None,
        metadata: dict | None = None,
    ) -> None:
        self._start_span("approval", name, input_payload=input_payload, metadata=metadata)

    def on_approval_end(self, name: str, *, output_payload: dict | None = None) -> None:
        self._end_span("approval", name, output_payload=output_payload)

    def _start_span(
        self,
        span_type: str,
        name: str,
        *,
        input_payload: dict | None = None,
        metadata: dict | None = None,
    ) -> None:
        trace = self._require_trace()
        span = trace.span(
            span_type=span_type,
            name=name,
            input_payload=input_payload or {},
            metadata=metadata or {},
        )
        span.__enter__()
        self._active_spans[(span_type, name)] = span

    def _end_span(self, span_type: str, name: str, *, output_payload: dict | None = None) -> None:
        span = self._active_spans.pop((span_type, name), None)
        if span is None:
            return
        if output_payload is not None:
            span.set_output(output_payload)
        span.__exit__(None, None, None)

    def _error_span(self, span_type: str, name: str, error: BaseException) -> None:
        span = self._active_spans.pop((span_type, name), None)
        if span is None:
            return
        span.__exit__(type(error), error, None)

    def _require_trace(self) -> TraceContext:
        if self._trace is None:
            self.start_run()
        if self._trace is None:
            raise RuntimeError("AgentOps LangGraph callback failed to start trace")
        return self._trace
