from contextlib import contextmanager
from collections.abc import Iterator

from agentops_client.client import AgentOpsClient, SpanContext, TraceContext


@contextmanager
def trace(client: AgentOpsClient, **kwargs) -> Iterator[TraceContext]:
    with client.trace(**kwargs) as trace_context:
        yield trace_context


@contextmanager
def span(trace_context: TraceContext, **kwargs) -> Iterator[SpanContext]:
    with trace_context.span(**kwargs) as span_context:
        yield span_context
