from __future__ import annotations

import logging
from typing import Any

from celery import Celery, Task
from celery.signals import after_setup_logger, after_setup_task_logger
from kombu import Exchange, Queue

from app.core.config import settings

logger = logging.getLogger(__name__)

_task_queues = (
    Queue("default", Exchange("default"), routing_key="default"),
    Queue("ai", Exchange("ai"), routing_key="ai.#"),
    Queue("email", Exchange("email"), routing_key="email.#"),
    Queue("storage", Exchange("storage"), routing_key="storage.#"),
    Queue("background", Exchange("background"), routing_key="background.#"),
)


def create_celery() -> Celery:
    app = Celery(
        main=settings.APP_NAME.lower().replace(" ", "_"),
        broker=settings.CELERY_BROKER_URL,
        backend=settings.CELERY_RESULT_BACKEND,
    )

    app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
        task_store_errors_even_if_ignored=True,
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        worker_prefetch_multiplier=1,
        worker_max_tasks_per_child=200,
        worker_max_memory_per_child=300_000,
        result_expires=3600 * 24 * 7,
        task_soft_time_limit=300,
        task_time_limit=600,
        task_queues=_task_queues,
        task_default_queue="default",
        task_default_exchange="default",
        task_default_routing_key="default",
        task_routes={
            "app.infrastructure.background_tasks.tasks.*": {"queue": "background"},
        },
        beat_schedule={},
        beat_scheduler="celery.beat.PersistentScheduler",
    )

    class BaseTaskWithErrorHandling(Task):
        abstract = True
        autoretry_for: tuple[type[Exception], ...] = (
            ConnectionError,
            TimeoutError,
            OSError,
        )
        max_retries = 3
        default_retry_delay = 30
        retry_backoff = True
        retry_backoff_max = 600
        retry_jitter = True

        def on_failure(self, exc: Exception, task_id: str, args: tuple[Any, ...], kwargs: dict[str, Any], einfo: Any) -> None:
            logger.exception(
                "Task %s failed: %s",
                self.name,
                exc,
                extra={"task_id": task_id, "args": args, "kwargs": kwargs},
            )
            super().on_failure(exc, task_id, args, kwargs, einfo)

        def after_return(self, status: str, retval: Any, task_id: str, args: tuple[Any, ...], kwargs: dict[str, Any], einfo: Any) -> None:
            logger.info(
                "Task %s completed: status=%s",
                self.name,
                status,
                extra={"task_id": task_id},
            )

    app.Task = BaseTaskWithErrorHandling

    return app


celery_app = create_celery()


@after_setup_logger.connect
def setup_celery_logger(logger: logging.Logger, **kwargs: Any) -> None:
    logger.setLevel(settings.LOG_LEVEL.upper())


@after_setup_task_logger.connect
def setup_celery_task_logger(logger: logging.Logger, **kwargs: Any) -> None:
    logger.setLevel(settings.LOG_LEVEL.upper())
