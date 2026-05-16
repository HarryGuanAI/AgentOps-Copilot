from datetime import datetime

from pydantic import BaseModel, Field


class SummaryRef(BaseModel):
    id: str
    name: str | None = None


class AgentSummary(SummaryRef):
    agent_type: str
    environment: str


class RunSummary(BaseModel):
    id: str
    trace_id: str
    user_input: str
    status: str
    risk_level: str | None = None
    overall_score: int | None = None


class AlertRuleSummary(BaseModel):
    id: str
    name: str
    rule_type: str


class AlertResponse(BaseModel):
    id: str
    agent_id: str | None = None
    run_id: str | None = None
    rule_id: str | None = None
    alert_type: str
    severity: str
    status: str
    title: str
    description: str
    evidence: dict
    suggested_actions: list
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    agent: AgentSummary | None = None
    run: RunSummary | None = None
    rule: AlertRuleSummary | None = None


class AlertListResponse(BaseModel):
    items: list[AlertResponse]
    total: int
    page: int
    page_size: int


class AlertUpdateRequest(BaseModel):
    status: str


class AlertRuleResponse(BaseModel):
    id: str
    name: str
    rule_type: str
    agent_id: str | None = None
    enabled: bool
    thresholds: dict
    window_minutes: int
    severity: str
    created_at: datetime
    updated_at: datetime
    agent: AgentSummary | None = None


class AlertRuleListResponse(BaseModel):
    items: list[AlertRuleResponse]
    total: int
    page: int
    page_size: int


class AlertRuleUpdateRequest(BaseModel):
    enabled: bool | None = None
    thresholds: dict | None = None
    window_minutes: int | None = Field(default=None, ge=1)
    severity: str | None = None
