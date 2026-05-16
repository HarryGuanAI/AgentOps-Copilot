from datetime import datetime

from pydantic import BaseModel


class ReportCreateRequest(BaseModel):
    report_type: str
    title: str
    scope: dict
    content_markdown: str
    agent_id: str | None = None
    run_id: str | None = None
    evaluation_job_id: str | None = None
    created_by: str = "api"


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


class EvaluationJobSummary(SummaryRef):
    status: str
    average_score: str | None = None
    pass_rate: str | None = None


class ReportResponse(BaseModel):
    id: str
    report_type: str
    title: str
    scope: dict
    content_markdown: str
    agent_id: str | None = None
    run_id: str | None = None
    evaluation_job_id: str | None = None
    created_by: str
    created_at: datetime
    agent: AgentSummary | None = None
    run: RunSummary | None = None
    evaluation_job: EvaluationJobSummary | None = None


class ReportListResponse(BaseModel):
    items: list[ReportResponse]
    total: int
    page: int
    page_size: int
