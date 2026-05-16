from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class AgentSummary(BaseModel):
    id: str
    name: str
    agent_type: str
    environment: str


class AgentVersionSummary(BaseModel):
    id: str
    version: str
    model_name: str | None = None


class RunListItem(BaseModel):
    id: str
    trace_id: str
    user_input: str
    input_summary: str | None = None
    status: str
    risk_level: str | None = None
    overall_score: int | None = None
    failure_reason: str | None = None
    started_at: datetime
    latency_ms: int | None = None
    total_tokens: int | None = None
    estimated_cost: Decimal | None = None
    alert_count: int
    agent: AgentSummary
    agent_version: AgentVersionSummary | None = None


class RunListResponse(BaseModel):
    items: list[RunListItem]
    total: int
    page: int
    page_size: int


class RunDetail(RunListItem):
    source: str
    ended_at: datetime | None = None
    metadata: dict = Field(default_factory=dict)


class SpanResponse(BaseModel):
    id: str
    span_id: str
    parent_span_id: str | None = None
    span_type: str
    name: str
    status: str
    started_at: datetime
    ended_at: datetime | None = None
    latency_ms: int | None = None
    input_payload: dict
    output_payload: dict
    error_payload: dict | None = None
    metadata: dict = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class EvidenceResponse(BaseModel):
    id: str
    evidence_type: str
    title: str
    summary: str | None = None
    payload: dict
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EvaluationResponse(BaseModel):
    id: str
    evaluation_type: str
    status: str
    score: int
    risk_level: str
    metrics: dict
    judge_output: dict
    suggestions: dict
    model_name: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

