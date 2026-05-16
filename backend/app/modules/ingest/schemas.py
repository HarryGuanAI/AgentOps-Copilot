from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class IngestRunPayload(BaseModel):
    trace_id: str
    agent_name: str
    agent_type: str
    agent_version: str = "unknown"
    environment: str = "default"
    integration_type: str = "sdk"
    model_name: str | None = None
    prompt_hash: str | None = None
    config: dict = Field(default_factory=dict)
    user_input: str
    status: str
    failure_reason: str | None = None
    risk_level: str | None = None
    overall_score: int | None = None
    started_at: datetime
    ended_at: datetime | None = None
    latency_ms: int | None = None
    total_tokens: int | None = None
    estimated_cost: Decimal | None = None
    metadata: dict = Field(default_factory=dict)


class IngestSpanPayload(BaseModel):
    span_id: str
    parent_span_id: str | None = None
    span_type: str
    name: str
    status: str
    started_at: datetime
    ended_at: datetime | None = None
    latency_ms: int | None = None
    input_payload: dict = Field(default_factory=dict)
    output_payload: dict = Field(default_factory=dict)
    error_payload: dict | None = None
    metadata: dict = Field(default_factory=dict)


class TraceIngestRequest(BaseModel):
    run: IngestRunPayload
    spans: list[IngestSpanPayload]


class IngestAgentSummary(BaseModel):
    id: str
    name: str
    agent_type: str
    environment: str


class IngestAgentVersionSummary(BaseModel):
    id: str
    version: str
    model_name: str | None = None


class TraceIngestResponse(BaseModel):
    run_id: str
    trace_id: str
    created: bool
    span_count: int
    agent: IngestAgentSummary
    agent_version: IngestAgentVersionSummary
