from pydantic import BaseModel, Field


class SpanPayload(BaseModel):
    span_id: str
    span_type: str
    name: str
    status: str
    input_payload: dict = Field(default_factory=dict)
    output_payload: dict = Field(default_factory=dict)


class TracePayload(BaseModel):
    trace_id: str
    agent_name: str
    agent_type: str
    agent_version: str
    spans: list[SpanPayload] = Field(default_factory=list)

