from app.infrastructure.background_tasks.celery_app import celery_app, BaseTask

__all__ = [
    "celery_app",
    "BaseTask",
]
