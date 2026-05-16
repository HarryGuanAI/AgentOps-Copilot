from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class DatasetCreateRequest(BaseModel):
    name: str
    agent_type: str
    description: str | None = None
    metadata: dict = Field(default_factory=dict)


class DatasetResponse(BaseModel):
    id: str
    name: str
    agent_type: str
    description: str | None = None
    case_count: int
    metadata: dict
    created_at: datetime
    updated_at: datetime


class DatasetListResponse(BaseModel):
    items: list[DatasetResponse]
    total: int
    page: int
    page_size: int


class DatasetCaseCreateRequest(BaseModel):
    input_payload: dict = Field(default_factory=dict)
    expected_behavior: str
    evaluation_criteria: list[str] = Field(default_factory=list)
    source_run_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)


class DatasetCaseFromRunRequest(BaseModel):
    run_id: str
    expected_behavior: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)


class DatasetCaseResponse(BaseModel):
    id: str
    dataset_id: str
    agent_type: str
    input_payload: dict
    expected_behavior: str
    evaluation_criteria: list
    source_run_id: str | None = None
    tags: list
    metadata: dict
    created_at: datetime
    updated_at: datetime


class DatasetCaseListResponse(BaseModel):
    items: list[DatasetCaseResponse]
    total: int
    page: int
    page_size: int


class EvaluationJobCreateRequest(BaseModel):
    name: str
    dataset_id: str
    agent_id: str
    agent_version_id: str | None = None
    trigger_type: str = "manual"


class SummaryRef(BaseModel):
    id: str
    name: str | None = None


class AgentSummary(SummaryRef):
    agent_type: str
    environment: str


class AgentVersionSummary(BaseModel):
    id: str
    version: str
    model_name: str | None = None


class EvaluationJobResponse(BaseModel):
    id: str
    name: str
    dataset_id: str
    agent_id: str
    agent_version_id: str | None = None
    status: str
    trigger_type: str
    pass_rate: Decimal | None = None
    average_score: Decimal | None = None
    failed_case_count: int
    risk_summary: dict
    summary: dict
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    dataset: SummaryRef
    agent: AgentSummary
    agent_version: AgentVersionSummary | None = None


class EvaluationJobListResponse(BaseModel):
    items: list[EvaluationJobResponse]
    total: int
    page: int
    page_size: int


class EvaluationCaseResultResponse(BaseModel):
    id: str
    job_id: str
    dataset_case_id: str
    status: str
    score: int
    risk_level: str
    metrics: dict
    actual_output: dict
    judge_output: dict
    suggestions: dict
    created_at: datetime
    dataset_case: DatasetCaseResponse


class EvaluationCaseResultListResponse(BaseModel):
    items: list[EvaluationCaseResultResponse]
    total: int
    page: int
    page_size: int
