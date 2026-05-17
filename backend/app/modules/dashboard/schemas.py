from pydantic import BaseModel


class AgentSummary(BaseModel):
    id: str
    name: str
    agent_type: str
    environment: str


class DashboardMetrics(BaseModel):
    total_runs: int
    success_rate: float
    average_score: float | None
    high_risk_runs: int
    open_alerts: int
    average_latency_ms: int
    total_tokens: int
    estimated_cost: str


class RiskTrendItem(BaseModel):
    risk_level: str
    run_count: int
    average_score: float | None


class AgentRiskRankingItem(BaseModel):
    agent: AgentSummary
    total_runs: int
    high_risk_runs: int
    open_alerts: int
    average_score: float | None


class RecentIssueItem(BaseModel):
    object_type: str
    object_id: str
    title: str
    severity: str
    status: str
    agent: AgentSummary | None = None
    created_at: str


class DashboardOverviewResponse(BaseModel):
    metrics: DashboardMetrics
    risk_trends: list[RiskTrendItem]
    agent_risk_ranking: list[AgentRiskRankingItem]
    recent_issues: list[RecentIssueItem]
