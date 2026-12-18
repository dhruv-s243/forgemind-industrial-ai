from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "industrial_ai_workers",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    beat_schedule={
        "periodic-low-stock-alert-check": {
            "task": "app.workers.tasks.evaluate_operational_alerts_task",
            "schedule": 1800.0,
        },
    },
)
