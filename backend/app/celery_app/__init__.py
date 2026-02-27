"""
RAG Test Harness — Celery Application
Task queue for async evaluation processing.
"""

from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "rag_test_harness",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_default_queue="evaluations",
    task_routes={
        "app.celery_app.tasks.run_evaluation_task": {"queue": "evaluations"},
    },
    beat_schedule={},
)

celery_app.autodiscover_tasks(["app.celery_app"])
