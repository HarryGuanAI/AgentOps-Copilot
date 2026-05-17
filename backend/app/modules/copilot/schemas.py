from typing import Literal

from pydantic import BaseModel, Field


class RunDiagnosisRequest(BaseModel):
    run_id: str
    question: str | None = None
    diagnoser: Literal["rule", "model_fake", "model_real"] | None = None


class EvidenceRef(BaseModel):
    evidence_type: str
    title: str
    summary: str
    source_id: str | None = None


class SuggestedAction(BaseModel):
    action_type: str
    action_id: str | None = None
    status: str
    title: str
    description: str


class RunDiagnosisResponse(BaseModel):
    session_id: str
    assistant_message_id: str
    run_id: str
    trace_id: str
    diagnosis_conclusion: str
    evidence_refs: list[EvidenceRef]
    business_risks: list[str]
    optimization_suggestions: list[str]
    suggested_actions: list[SuggestedAction]


class ConfirmRegressionDatasetRequest(BaseModel):
    run_id: str
    dataset_id: str | None = None
    action_id: str | None = None


class CopilotStreamRequest(BaseModel):
    question: str | None = None


class CopilotChatStreamRequest(BaseModel):
    question: str
    scope: dict = Field(default_factory=dict)
    session_id: str | None = None
    include_demo: bool = True


class DatasetCaseSummary(BaseModel):
    id: str
    dataset_id: str
    dataset_name: str
    source_run_id: str | None
    input_payload: dict
    expected_behavior: str
    evaluation_criteria: list
    tags: list
    metadata: dict


class CopilotActionConfirmResponse(BaseModel):
    action_type: str
    action_id: str
    session_id: str
    status: str
    created: bool
    dataset_id: str
    dataset_case: DatasetCaseSummary


class CopilotMessageSummary(BaseModel):
    id: str
    role: str
    content: str
    scope: dict
    evidence_refs: list
    action_refs: list
    created_at: str


class CopilotActionSummary(BaseModel):
    id: str
    action_type: str
    status: str
    summary: str
    payload: dict
    result_payload: dict | None = None


class CopilotSessionMessagesResponse(BaseModel):
    session_id: str
    messages: list[CopilotMessageSummary]
    actions: list[CopilotActionSummary]


class CopilotSessionSummary(BaseModel):
    id: str
    title: str
    scope: dict
    message_count: int
    pending_action_count: int
    last_message_role: str | None = None
    last_message_preview: str | None = None
    created_at: str
    updated_at: str


class CopilotSessionListResponse(BaseModel):
    total: int
    items: list[CopilotSessionSummary]
