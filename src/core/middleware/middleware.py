"""FastAPI middleware for request tracking and logging."""

import logging
import time
import uuid
from collections.abc import Callable
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware to add request ID tracking to all requests."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with request ID tracking."""
        # Generate or extract request ID
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

        # Add request ID to request state
        request.state.request_id = request_id

        # Add request ID to logger context
        old_factory = logging.getLogRecordFactory()

        def record_factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
            record = old_factory(*args, **kwargs)
            record.request_id = request_id
            return record

        logging.setLogRecordFactory(record_factory)

        # Log request start
        start_time = time.perf_counter()
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={
                "extra_fields": {
                    "method": request.method,
                    "path": request.url.path,
                    "client": request.client.host if request.client else None,
                }
            },
        )

        try:
            response = await call_next(request)
            execution_time_ms = (time.perf_counter() - start_time) * 1000

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            # Log request completion
            logger.info(
                f"Request completed: {request.method} {request.url.path} - "
                f"{response.status_code} in {execution_time_ms:.2f}ms",
                extra={
                    "extra_fields": {
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "execution_time_ms": round(execution_time_ms, 2),
                    }
                },
            )

            return response  # type: ignore[no-any-return]

        except Exception as exc:
            execution_time_ms = (time.perf_counter() - start_time) * 1000

            logger.error(
                f"Request failed: {request.method} {request.url.path} - "
                f"{type(exc).__name__} after {execution_time_ms:.2f}ms",
                exc_info=True,
                extra={
                    "extra_fields": {
                        "method": request.method,
                        "path": request.url.path,
                        "error_type": type(exc).__name__,
                        "execution_time_ms": round(execution_time_ms, 2),
                    }
                },
            )

            # Restore original factory
            logging.setLogRecordFactory(old_factory)
            raise

        finally:
            # Restore original factory
            logging.setLogRecordFactory(old_factory)
