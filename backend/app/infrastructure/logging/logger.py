from __future__ import annotations

import logging
import os
import sys
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import structlog
from structlog.processors import JSONRenderer
from structlog.types import EventDict, Processor

from app.core.config import settings


def add_app_context(logger: logging.Logger, name: str, event_dict: EventDict) -> EventDict:
    event_dict["app"] = settings.APP_NAME
    event_dict["version"] = settings.APP_VERSION
    event_dict["environment"] = settings.ENVIRONMENT
    return event_dict


def add_timestamp(logger: logging.Logger, name: str, event_dict: EventDict) -> EventDict:
    import datetime
    event_dict["timestamp"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return event_dict


def add_request_id(logger: logging.Logger, name: str, event_dict: EventDict) -> EventDict:
    request_id = event_dict.pop("request_id", None) or os.environ.get("REQUEST_ID")
    if request_id:
        event_dict["request_id"] = request_id
    return event_dict


def setup_logging() -> None:
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    shared_processors: list[Processor] = [
        structlog.stdlib.add_log_level,
        add_timestamp,
        add_app_context,
        add_request_id,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.stdlib.ExtraAdder(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if settings.LOG_FORMAT == "json":
        renderer = JSONRenderer(serializer=settings.model_dump_json)
    else:
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            *shared_processors,
            structlog.stdlib.rename_event_id,
            renderer,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    root = logging.getLogger()
    root.setLevel(log_level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )
    handler.setFormatter(formatter)

    root.handlers.clear()
    root.addHandler(handler)

    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.handlers.clear()
    uvicorn_logger.propagate = True

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("botocore").setLevel(logging.WARNING)
    logging.getLogger("aiokafka").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)

    logger = structlog.get_logger()
    logger.info("Logging configured", level=settings.LOG_LEVEL, format=settings.LOG_FORMAT)


def get_logger(name: Optional[str] = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name or __name__)


class RequestIDMiddleware:
    def __init__(
        self,
        get_response: Callable[[Any], Awaitable[Any]],
    ) -> None:
        self.get_response = get_response

    async def __call__(self, request: Any) -> Any:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        os.environ["REQUEST_ID"] = request_id
        request.state.request_id = request_id
        response = await self.get_response(request)
        response.headers["X-Request-ID"] = request_id
        return response
