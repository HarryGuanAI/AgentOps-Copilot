from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "agentops_copilot",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_time_limit=300,
    task_soft_time_limit=240,
    task_default_queue="default",
    task_routes={
        "app.workers.tasks.run_evaluation_pipeline": {"queue": "evaluation"},
        "app.workers.tasks.evaluate_run": {"queue": "evaluation"},
        "app.workers.tasks.extract_run_evidence": {"queue": "evaluation"},
        "app.workers.tasks.evaluate_dataset_job": {"queue": "evaluation"},
        "app.workers.tasks.check_alert_rules": {"queue": "alerts"},
        "app.workers.tasks.generate_report": {"queue": "reports"},
    },
)
