from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.copilot.schemas import RunDiagnosisRequest, RunDiagnosisResponse
from app.modules.copilot.service import build_run_diagnosis
from app.modules.runs import repository as runs_repository

router = APIRouter(prefix="/copilot", tags=["copilot"])


@router.post("/run-diagnosis", response_model=RunDiagnosisResponse)
def diagnose_run(payload: RunDiagnosisRequest, db: Session = Depends(get_db)) -> RunDiagnosisResponse:
    if runs_repository.get_run_detail(db, payload.run_id) is None:
        raise HTTPException(status_code=404, detail="Run 不存在")

    diagnosis = build_run_diagnosis(db, payload.run_id)
    if diagnosis is None:
        raise HTTPException(status_code=404, detail="Evaluation 不存在")
    return diagnosis
