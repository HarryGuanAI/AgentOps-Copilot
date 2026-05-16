from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import settings
from app.core.health import check_database, check_redis

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    version: str


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    database_status = "ok"
    redis_status = "ok"

    if settings.HEALTH_CHECK_DEPENDENCIES:
        database_status = check_database()
        redis_status = check_redis()

    overall_status = "ok" if database_status == "ok" and redis_status == "ok" else "degraded"
    return HealthResponse(
        status=overall_status,
        database=database_status,
        redis=redis_status,
        version=settings.APP_VERSION,
    )

