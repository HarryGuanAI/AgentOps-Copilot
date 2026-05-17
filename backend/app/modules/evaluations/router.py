from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.evaluations import service
from app.modules.evaluations.schemas import (
    DatasetCaseCreateRequest,
    DatasetCaseFromRunRequest,
    DatasetCaseListResponse,
    DatasetCaseResponse,
    DatasetCreateRequest,
    DatasetListResponse,
    DatasetResponse,
    EvaluationCaseResultListResponse,
    EvaluationJobCreateRequest,
    EvaluationJobListResponse,
    EvaluationJobResponse,
)
from app.workers.tasks import enqueue_evaluation_dataset_job

router = APIRouter(tags=["evaluations"])


@router.get("/datasets", response_model=DatasetListResponse)
def list_datasets(
    page: int = 1,
    page_size: int = 20,
    include_demo: bool = True,
    db: Session = Depends(get_db),
) -> DatasetListResponse:
    items, total = service.list_datasets(db, page=page, page_size=page_size, include_demo=include_demo)
    return DatasetListResponse(
        items=[service.dataset_response(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/datasets", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
def create_dataset(payload: DatasetCreateRequest, db: Session = Depends(get_db)) -> DatasetResponse:
    return service.dataset_response(service.create_dataset(db, payload))


@router.get("/datasets/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: str, db: Session = Depends(get_db)) -> DatasetResponse:
    dataset = service.get_dataset(db, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset 不存在")
    return service.dataset_response(dataset)


@router.get("/datasets/{dataset_id}/cases", response_model=DatasetCaseListResponse)
def list_dataset_cases(
    dataset_id: str,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
) -> DatasetCaseListResponse:
    if service.get_dataset(db, dataset_id) is None:
        raise HTTPException(status_code=404, detail="Dataset 不存在")
    items, total = service.list_dataset_cases(db, dataset_id, page=page, page_size=page_size)
    return DatasetCaseListResponse(
        items=[service.case_response(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/datasets/{dataset_id}/cases", response_model=DatasetCaseResponse, status_code=status.HTTP_201_CREATED)
def create_dataset_case(
    dataset_id: str,
    payload: DatasetCaseCreateRequest,
    db: Session = Depends(get_db),
) -> DatasetCaseResponse:
    dataset = service.get_dataset(db, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset 不存在")
    return service.case_response(service.create_dataset_case(db, dataset, payload))


@router.post("/datasets/{dataset_id}/cases:from-run", response_model=DatasetCaseResponse)
def create_dataset_case_from_run(
    dataset_id: str,
    payload: DatasetCaseFromRunRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> DatasetCaseResponse:
    dataset = service.get_dataset(db, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset 不存在")
    case, created = service.create_dataset_case_from_run(db, dataset, payload)
    if case is None:
        raise HTTPException(status_code=404, detail="Run 不存在")
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return service.case_response(case)


@router.get("/evaluation-jobs", response_model=EvaluationJobListResponse)
def list_evaluation_jobs(
    page: int = 1,
    page_size: int = 20,
    include_demo: bool = True,
    db: Session = Depends(get_db),
) -> EvaluationJobListResponse:
    items, total = service.list_evaluation_jobs(db, page=page, page_size=page_size, include_demo=include_demo)
    return EvaluationJobListResponse(
        items=[service.job_response(db, item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/evaluation-jobs", response_model=EvaluationJobResponse, status_code=status.HTTP_201_CREATED)
def create_evaluation_job(
    payload: EvaluationJobCreateRequest,
    db: Session = Depends(get_db),
) -> EvaluationJobResponse:
    job = service.create_evaluation_job(db, payload)
    if job is None:
        raise HTTPException(status_code=404, detail="Dataset、Agent 或 Agent Version 不存在")
    enqueue_evaluation_dataset_job(job.id)
    return service.job_response(db, job)


@router.get("/evaluation-jobs/{job_id}", response_model=EvaluationJobResponse)
def get_evaluation_job(job_id: str, db: Session = Depends(get_db)) -> EvaluationJobResponse:
    job = service.get_evaluation_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Evaluation Job 不存在")
    return service.job_response(db, job)


@router.get("/evaluation-jobs/{job_id}/case-results", response_model=EvaluationCaseResultListResponse)
def list_evaluation_case_results(
    job_id: str,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
) -> EvaluationCaseResultListResponse:
    if service.get_evaluation_job(db, job_id) is None:
        raise HTTPException(status_code=404, detail="Evaluation Job 不存在")
    items, total = service.list_case_results(db, job_id, page=page, page_size=page_size)
    return EvaluationCaseResultListResponse(
        items=[service.case_result_response(db, item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )
