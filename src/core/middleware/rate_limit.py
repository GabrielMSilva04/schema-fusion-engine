"""Rate limiting middleware for FastAPI."""

import logging
from collections import defaultdict
from time import time
from typing import Any

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.core.infrastructure.config import settings

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware using token bucket algorithm."""

    def __init__(
        self,
        app: Any,
        requests_per_minute: int = 60,
    ) -> None:
        """
        Initialize rate limiting middleware.

        Args:
            app: FastAPI application
            requests_per_minute: Maximum requests per minute per IP
        """
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._cleanup_interval = 60  # Clean up old entries every 60 seconds
        self._last_cleanup = time()

    def _cleanup_old_entries(self) -> None:
        """Remove old request timestamps."""
        current_time = time()
        if current_time - self._last_cleanup < self._cleanup_interval:
            return

        cutoff_time = current_time - 60  # Keep only last minute

        for ip in list(self._requests.keys()):
            self._requests[ip] = [ts for ts in self._requests[ip] if ts > cutoff_time]
            if not self._requests[ip]:
                del self._requests[ip]

        self._last_cleanup = current_time

    def _is_rate_limited(self, client_ip: str) -> bool:
        """Check if client IP is rate limited."""
        current_time = time()
        cutoff_time = current_time - 60  # Last minute

        # Clean up old entries
        self._requests[client_ip] = [ts for ts in self._requests[client_ip] if ts > cutoff_time]

        # Check if limit exceeded
        if len(self._requests[client_ip]) >= self.requests_per_minute:
            return True

        # Add current request
        self._requests[client_ip].append(current_time)
        return False

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        """Process request with rate limiting."""
        if not settings.rate_limit_enabled:
            return await call_next(request)  # type: ignore[no-any-return]

        # Get client IP
        client_ip = request.client.host if request.client else "unknown"

        # Skip rate limiting for health check endpoint
        if request.url.path == "/health":
            return await call_next(request)  # type: ignore[no-any-return]

        # Check rate limit
        if self._is_rate_limited(client_ip):
            logger.warning(
                f"Rate limit exceeded for IP: {client_ip}",
                extra={
                    "extra_fields": {
                        "client_ip": client_ip,
                        "path": request.url.path,
                        "limit": self.requests_per_minute,
                    },
                },
            )
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "message": f"Maximum {self.requests_per_minute} requests per minute allowed",
                    "retry_after": 60,
                },
                headers={"Retry-After": "60"},
            )

        # Cleanup old entries periodically
        self._cleanup_old_entries()

        return await call_next(request)  # type: ignore[no-any-return]
