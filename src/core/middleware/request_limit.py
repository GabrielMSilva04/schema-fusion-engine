"""Request size limiting middleware for SchemaFusion API."""

import logging
from collections.abc import Callable

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from src.core.infrastructure.config import settings

logger = logging.getLogger(__name__)


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Middleware to limit request body size."""

    def __init__(self, app: Callable, max_size_mb: int = 10) -> None:
        """
        Initialize request size limit middleware.

        Args:
            app: ASGI application
            max_size_mb: Maximum request body size in MB
        """
        super().__init__(app)
        self.max_size_bytes = max_size_mb * 1024 * 1024  # Convert MB to bytes

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Check request size before processing.

        Note: FastAPI/Starlette reads the request body, so we check
        Content-Length header. For streaming requests, this may not
        be accurate, but it provides basic protection.
        """
        # Check Content-Length header if present
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size = int(content_length)
                if size > self.max_size_bytes:
                    logger.warning(
                        f"Request body too large: {size} bytes (max: {self.max_size_bytes})",
                        extra={
                            "extra_fields": {
                                "request_size_bytes": size,
                                "max_size_bytes": self.max_size_bytes,
                                "path": request.url.path,
                            }
                        },
                    )
                    return Response(
                        content=f"Request body too large. Maximum size: {settings.max_request_size_mb}MB",
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    )
            except ValueError:
                # Invalid content-length, allow request to proceed
                pass

        response: Response = await call_next(request)
        return response
