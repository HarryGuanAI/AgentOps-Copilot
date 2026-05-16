from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.modules.ingest.schemas import TraceIngestRequest, TraceIngestResponse
from app.modules.ingest.service import ingest_trace
from app.workers.tasks import enqueue_run_evaluation_pipeline

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/traces", response_model=TraceIngestResponse, status_code=status.HTTP_202_ACCEPTED)
def ingest_traces(
    request: TraceIngestRequest,
    x_agentops_api_key: str | None = Header(default=None, alias="X-AgentOps-Api-Key"),
    db: Session = Depends(get_db),
) -> TraceIngestResponse:
    if x_agentops_api_key != settings.AGENTOPS_API_KEY:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的 AgentOps API Key")
    response = ingest_trace(db, request)
    enqueue_run_evaluation_pipeline(response.run_id)
    return response
