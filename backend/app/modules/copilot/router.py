import json
import time
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.copilot.schemas import (
    ConfirmRegressionDatasetRequest,
    CopilotActionConfirmResponse,
    CopilotChatStreamRequest,
    CopilotSessionListResponse,
    CopilotSessionMessagesResponse,
    CopilotStreamRequest,
    RunDiagnosisRequest,
    RunDiagnosisResponse,
)
from app.modules.copilot.service import (
    build_run_diagnosis,
    build_system_chat_stream_payload,
    confirm_add_to_regression_dataset,
    list_sessions,
    get_session_messages,
    get_session_stream_payload,
)
from app.modules.copilot.model_diagnoser import ModelDiagnosisError
from app.modules.runs import repository as runs_repository

router = APIRouter(prefix="/copilot", tags=["copilot"])
STREAM_CHUNK_DELAY_SECONDS = 0.03


@router.get("/sessions", response_model=CopilotSessionListResponse)
def list_copilot_sessions(db: Session = Depends(get_db)) -> CopilotSessionListResponse:
    return list_sessions(db)


@router.post("/run-diagnosis", response_model=RunDiagnosisResponse)
def diagnose_run(payload: RunDiagnosisRequest, db: Session = Depends(get_db)) -> RunDiagnosisResponse:
    if runs_repository.get_run_detail(db, payload.run_id) is None:
        raise HTTPException(status_code=404, detail="Run 不存在")

    try:
        diagnosis = build_run_diagnosis(db, payload.run_id, payload.diagnoser, payload.question)
    except ModelDiagnosisError as exc:
        raise HTTPException(status_code=503, detail=f"Copilot 模型不可用：{exc}") from exc
    if diagnosis is None:
        raise HTTPException(status_code=404, detail="Evaluation 不存在")
    return diagnosis


@router.post(
    "/actions/add-to-regression-dataset:confirm",
    response_model=CopilotActionConfirmResponse,
)
def confirm_add_to_regression_dataset_action(
    payload: ConfirmRegressionDatasetRequest,
    db: Session = Depends(get_db),
) -> CopilotActionConfirmResponse:
    if runs_repository.get_run_detail(db, payload.run_id) is None:
        raise HTTPException(status_code=404, detail="Run 不存在")

    action_result = confirm_add_to_regression_dataset(db, payload.run_id, payload.dataset_id, payload.action_id)
    if action_result is None:
        raise HTTPException(status_code=404, detail="Dataset 或 Evaluation 不存在")
    return action_result


@router.get("/sessions/{session_id}/messages", response_model=CopilotSessionMessagesResponse)
def list_session_messages(session_id: str, db: Session = Depends(get_db)) -> CopilotSessionMessagesResponse:
    messages = get_session_messages(db, session_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Copilot 会话不存在")
    return messages


@router.post("/sessions/{session_id}/messages:stream")
def stream_session_messages(
    session_id: str,
    _payload: CopilotStreamRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    stream_payload = get_session_stream_payload(db, session_id)
    if stream_payload is None:
        raise HTTPException(status_code=404, detail="Copilot 会话不存在")

    return StreamingResponse(_sse_events(stream_payload), media_type="text/event-stream")


@router.post("/messages:stream")
def stream_system_chat_messages(
    payload: CopilotChatStreamRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    stream_payload = build_system_chat_stream_payload(
        db,
        question=payload.question,
        scope=payload.scope,
        include_demo=payload.include_demo,
        session_id=payload.session_id,
    )
    return StreamingResponse(_sse_events(stream_payload), media_type="text/event-stream")


def _sse_events(payload: dict) -> Iterator[str]:
    content = payload.get("content") or ""
    for chunk in _message_chunks(content):
        yield _sse_event("message_delta", {"delta": chunk, "message_id": payload.get("message_id")})
        time.sleep(STREAM_CHUNK_DELAY_SECONDS)
    yield _sse_event("evidence_refs", {"items": payload.get("evidence_refs", [])})
    for action in payload.get("actions", []):
        yield _sse_event("action_created", action.model_dump() if hasattr(action, "model_dump") else action)
    yield _sse_event("done", {"session_id": payload.get("session_id"), "message_id": payload.get("message_id")})


def _message_chunks(content: str) -> list[str]:
    if not content:
        return [""]

    chunks: list[str] = []
    current = ""
    for char in content:
        current += char
        should_break = (
            len(current) >= 8 and char in {"，", "。", "；", "？", "！", "、", "\n"}
        ) or len(current) >= 18
        if should_break:
            chunks.append(current)
            current = ""
    if current:
        chunks.append(current)
    return chunks


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
