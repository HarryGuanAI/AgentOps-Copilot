from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.health_ping")
def health_ping() -> str:
    return "ok"

