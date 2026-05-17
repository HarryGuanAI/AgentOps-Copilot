from app.workers.celery_app import celery_app


def test_worker_registers_evaluation_pipeline_task() -> None:
    celery_app.loader.import_default_modules()

    assert "app.workers.tasks.run_evaluation_pipeline" in celery_app.tasks
    assert "app.workers.tasks.extract_run_evidence" in celery_app.tasks
    assert "app.workers.tasks.evaluate_run" in celery_app.tasks
    assert "app.workers.tasks.evaluate_dataset_job" in celery_app.tasks
