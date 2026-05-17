from sqlalchemy.orm import Session

from app.modules.copilot.orchestrator import (
    build_run_diagnosis as orchestrate_run_diagnosis,
    build_system_chat_stream_payload as orchestrate_system_chat_stream_payload,
    confirm_add_to_regression_dataset as orchestrate_add_to_regression_dataset,
    get_session_messages as orchestrate_session_messages,
    get_session_stream_payload as orchestrate_session_stream_payload,
    list_sessions as orchestrate_sessions,
)
from app.modules.copilot.schemas import (
    CopilotActionConfirmResponse,
    CopilotSessionListResponse,
    CopilotSessionMessagesResponse,
    RunDiagnosisResponse,
)


def build_run_diagnosis(
    session: Session,
    run_id: str,
    diagnoser: str | None = None,
    question: str | None = None,
) -> RunDiagnosisResponse | None:
    return orchestrate_run_diagnosis(session, run_id, diagnoser, question)


def list_sessions(session: Session, limit: int = 20) -> CopilotSessionListResponse:
    return orchestrate_sessions(session, limit)


def confirm_add_to_regression_dataset(
    session: Session,
    run_id: str,
    dataset_id: str | None = None,
    action_id: str | None = None,
) -> CopilotActionConfirmResponse | None:
    return orchestrate_add_to_regression_dataset(session, run_id, dataset_id, action_id)


def get_session_messages(session: Session, session_id: str) -> CopilotSessionMessagesResponse | None:
    return orchestrate_session_messages(session, session_id)


def get_session_stream_payload(session: Session, session_id: str) -> dict | None:
    return orchestrate_session_stream_payload(session, session_id)


def build_system_chat_stream_payload(
    session: Session,
    *,
    question: str,
    scope: dict,
    include_demo: bool,
    session_id: str | None = None,
) -> dict:
    return orchestrate_system_chat_stream_payload(
        session,
        question=question,
        scope=scope,
        include_demo=include_demo,
        session_id=session_id,
    )
