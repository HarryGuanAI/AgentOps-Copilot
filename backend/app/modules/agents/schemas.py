from datetime import datetime

from pydantic import BaseModel


class AgentVersionResponse(BaseModel):
    id: str
    agent_id: str
    version: str
    model_name: str | None = None
    prompt_hash: str | None = None
    config: dict
    is_active: bool
    release_notes: str | None = None
    created_at: datetime
    updated_at: datetime


class AgentHealthResponse(BaseModel):
    agent_id: str
    total_runs: int
    success_rate: float
    average_score: float | None
    high_risk_runs: int
    open_alerts: int
    average_latency_ms: int
    total_tokens: int
    estimated_cost: str
    recent_runs: list[dict]


class AgentResponse(BaseModel):
    id: str
    name: str
    agent_type: str
    environment: str
    status: str
    owner: str | None = None
    integration_type: str
    last_seen_at: datetime | None = None
    metadata: dict
    created_at: datetime
    updated_at: datetime
    current_version: AgentVersionResponse | None = None
    health: AgentHealthResponse


class AgentListResponse(BaseModel):
    items: list[AgentResponse]
    total: int
    page: int
    page_size: int


class AgentVersionListResponse(BaseModel):
    items: list[AgentVersionResponse]
    total: int
    page: int
    page_size: int
