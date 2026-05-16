from pydantic import BaseModel


class RunDiagnosisRequest(BaseModel):
    run_id: str
    question: str | None = None


class EvidenceRef(BaseModel):
    evidence_type: str
    title: str
    summary: str
    source_id: str | None = None


class SuggestedAction(BaseModel):
    action_type: str
    status: str
    title: str
    description: str


class RunDiagnosisResponse(BaseModel):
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
    status: str
    created: bool
    dataset_id: str
    dataset_case: DatasetCaseSummary
