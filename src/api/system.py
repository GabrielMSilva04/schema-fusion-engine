"""System endpoints for SchemaFusion API."""

from typing import Any

from fastapi import APIRouter, HTTPException, status

from src.core.infrastructure.config import settings
from src.core.monitoring.health_check import check_all, check_trino
from src.core.query.query_cache import query_cache
from src.core.query.trino_client import trino_client

router = APIRouter(tags=["system"])


@router.get(
    "/health",
    summary="Liveness probe",
    description="Simple health check to verify the API is running. Always returns 200 if the service is up.",
    responses={
        200: {
            "description": "Service is alive",
            "content": {
                "application/json": {
                    "example": {"status": "ok", "service": "schemafusion-api"}
                }
            },
        }
    },
)
async def health() -> dict[str, str]:
    """
    Liveness probe endpoint.

    This endpoint always returns 200 if the service is running.
    Used by Kubernetes/Docker to check if the container is alive.

    Returns:
        Simple status response
    """
    return {"status": "ok", "service": "schemafusion-api"}


@router.get(
    "/ready",
    summary="Readiness probe",
    description="Readiness check that verifies critical dependencies (Trino) are available.",
    responses={
        200: {
            "description": "Service is ready to accept requests",
            "content": {
                "application/json": {
                    "example": {
                        "status": "ready",
                        "service": "schemafusion-api",
                        "dependencies": {"trino": "ok"},
                    }
                }
            },
        },
        503: {
            "description": "Service is not ready (dependencies unavailable)",
            "content": {
                "application/json": {
                    "example": {
                        "status": "not_ready",
                        "service": "schemafusion-api",
                        "dependencies": {"trino": "unavailable"},
                    }
                }
            },
        },
    },
)
async def ready() -> dict[str, Any]:
    """
    Readiness probe endpoint.

    Checks if critical dependencies (Trino) are available.
    Returns 503 if dependencies are unavailable.

    Returns:
        Readiness status with dependency checks

    Raises:
        HTTPException: 503 if service is not ready
    """
    # Check critical dependency (Trino)
    trino_healthy, trino_msg = check_trino()

    dependencies = {
        "trino": "ok" if trino_healthy else "unavailable",
    }

    if not trino_healthy:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "not_ready",
                "service": "schemafusion-api",
                "dependencies": dependencies,
                "message": trino_msg,
            },
        )

    return {
        "status": "ready",
        "service": "schemafusion-api",
        "dependencies": dependencies,
    }


@router.get(
    "/health/detailed",
    summary="Detailed health check",
    description="Comprehensive health check of all services and dependencies.",
    responses={
        200: {
            "description": "Health status of all services",
            "content": {
                "application/json": {
                    "example": {
                        "overall": {"healthy": True, "check_duration_ms": 45.2},
                        "trino": {"healthy": True, "message": "Trino connected"},
                        "postgres": {"healthy": True, "message": "PostgreSQL connected"},
                        "mongodb": {"healthy": True, "message": "MongoDB connected"},
                        "redis": {"healthy": True, "message": "Redis connected"},
                    }
                }
            },
        }
    },
)
async def health_detailed() -> dict[str, Any]:
    """
    Detailed health check endpoint.

    Checks all service dependencies (Trino, PostgreSQL, MongoDB, Redis).
    Returns detailed status for each service.

    Returns:
        Detailed health status of all services
    """
    return check_all()


@router.get(
    "/stats",
    summary="System statistics",
    description="Get system statistics including cache, connection pool, and configuration.",
    responses={
        200: {
            "description": "System statistics",
            "content": {
                "application/json": {
                    "example": {
                        "service": "schemafusion-api",
                        "version": "0.11.0",
                        "connection_pool": {
                            "pool_size": 5,
                            "available": 3,
                            "created": 10,
                        },
                        "query_cache": {
                            "backend": "memory",
                            "size": 42,
                            "hits": 150,
                            "misses": 50,
                            "hit_rate": 75.0,
                        },
                        "config": {
                            "rate_limit_enabled": True,
                            "rate_limit_per_minute": 60,
                            "query_cache_enabled": True,
                        },
                    }
                }
            },
        }
    },
)
async def stats() -> dict[str, Any]:
    """
    Get system statistics.

    Returns statistics about:
    - Connection pool (size, available, created)
    - Query cache (backend, size, hits, misses, hit rate)
    - Configuration (rate limiting, caching settings)

    Returns:
        Dictionary with system statistics
    """
    stats_data: dict[str, Any] = {
        "service": "schemafusion-api",
        "version": "0.11.0",
    }

    # Connection pool stats
    if hasattr(trino_client, "_pool") and trino_client._pool:
        stats_data["connection_pool"] = trino_client._pool.stats()

    # Query cache stats
    if query_cache:
        stats_data["query_cache"] = query_cache.stats()

    # Configuration
    stats_data["config"] = {
        "rate_limit_enabled": settings.rate_limit_enabled,
        "rate_limit_per_minute": settings.rate_limit_per_minute,
        "query_cache_enabled": settings.query_cache_enabled,
        "query_cache_backend": settings.query_cache_backend,
        "connection_pool_size": settings.connection_pool_size,
    }

    return stats_data
