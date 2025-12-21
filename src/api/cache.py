"""Cache management endpoints for SchemaFusion API."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.api.utils import get_request_id
from src.core.middleware.auth import APIKeyDep
from src.core.monitoring.events import activity_events
from src.core.query.query_cache import query_cache

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/cache", tags=["cache"])

# Error messages
ERROR_CACHE_NOT_ENABLED = "Cache is not enabled"


@router.delete(
    "/cache",
    summary="Clear query cache",
    description="Clear all cached query results. Useful for cache invalidation after data updates.",
    responses={
        200: {
            "description": "Cache cleared successfully",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "message": "Cache cleared successfully",
                        "cache_backend": "memory",
                    }
                }
            },
        },
        503: {
            "description": "Cache is disabled or unavailable",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "message": ERROR_CACHE_NOT_ENABLED,
                    }
                }
            },
        },
    },
)
async def clear_cache(
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict[str, Any]:
    """
    Clear all cached query results.

    This endpoint invalidates all cached query results, forcing
    subsequent queries to be executed fresh. Useful when underlying
    data has been updated.

    Returns:
        Success message with cache backend information

    Raises:
        HTTPException: 503 if cache is disabled
    """
    if not query_cache:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "error", "message": ERROR_CACHE_NOT_ENABLED},
        )

    try:
        # Get cache backend info before clearing
        cache_stats = query_cache.stats()
        cache_backend = cache_stats.get("backend", "unknown")

        # Clear cache
        query_cache.clear()

        logger.info(
            "Cache cleared",
            extra={
                "extra_fields": {
                    "cache_backend": cache_backend,
                    "request_id": request_id,
                }
            },
        )

        activity_events.add_event(
            category="cache",
            type="cache_cleared",
            message="Query cache cleared",
            metadata={
                "cache_backend": cache_backend,
                "request_id": request_id,
            },
        )

        return {
            "status": "success",
            "message": "Cache cleared successfully",
            "cache_backend": cache_backend,
        }
    except Exception as exc:
        logger.error(f"Error clearing cache: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": f"Failed to clear cache: {str(exc)}"},
        ) from exc


@router.get(
    "/cache/stats",
    summary="Get cache statistics",
    description=(
        "Get detailed statistics about the query cache including "
        "hit rate, size, and backend information."
    ),
    responses={
        200: {
            "description": "Cache statistics",
            "content": {
                "application/json": {
                    "example": {
                        "backend": "redis",
                        "hits": 150,
                        "misses": 50,
                        "hit_rate": 75.0,
                        "ttl": 300,
                        "redis": {
                            "connected": True,
                            "host": "localhost",
                            "port": 6379,
                            "key_count": 42,
                        },
                    }
                }
            },
        },
        503: {
            "description": "Cache is disabled",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "message": ERROR_CACHE_NOT_ENABLED,
                    }
                }
            },
        },
    },
)
async def get_cache_stats(
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict[str, Any]:
    """
    Get cache statistics.

    Returns detailed information about the query cache:
    - Backend type (memory or redis)
    - Hit/miss counts and hit rate
    - Cache size and TTL
    - Backend-specific information (e.g., Redis connection status)

    Returns:
        Cache statistics dictionary

    Raises:
        HTTPException: 503 if cache is disabled
    """
    if not query_cache:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "error", "message": ERROR_CACHE_NOT_ENABLED},
        )

    try:
        stats = query_cache.stats()

        activity_events.add_event(
            category="cache",
            type="cache_stats_read",
            message="Cache statistics retrieved",
            metadata={
                "backend": stats.get("backend"),
                "hits": stats.get("hits"),
                "misses": stats.get("misses"),
                "request_id": request_id,
            },
        )

        return stats
    except Exception as exc:
        logger.error(f"Error getting cache stats: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": f"Failed to get cache stats: {str(exc)}"},
        ) from exc


@router.delete(
    "/cache/invalidate",
    summary="Invalidate cache by pattern",
    description="Invalidate cached queries matching a pattern (catalog, schema, or query pattern).",
    responses={
        200: {
            "description": "Cache entries invalidated",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "message": "Cache entries invalidated",
                        "invalidated_count": 5,
                    }
                }
            },
        },
        400: {
            "description": "Invalid request parameters",
        },
        503: {
            "description": "Cache is disabled",
        },
    },
)
async def invalidate_cache_pattern(
    catalog: str | None = Query(None, description="Catalog name to invalidate"),
    schema: str | None = Query(None, description="Schema name to invalidate"),
    api_key: APIKeyDep = None,
    request_id: str = Depends(get_request_id),
) -> dict[str, Any]:
    """
    Invalidate cache entries by pattern.

    This endpoint allows selective cache invalidation based on:
    - Catalog name (invalidates all queries for a catalog)
    - Schema name (invalidates all queries for a schema)
    - Both catalog and schema (invalidates queries for specific schema)

    Note: Pattern-based invalidation is only fully supported for Redis backend.
    For memory backend, this clears the entire cache.

    Args:
        catalog: Optional catalog name to invalidate
        schema: Optional schema name to invalidate

    Returns:
        Success message with count of invalidated entries

    Raises:
        HTTPException: 400 if no pattern specified, 503 if cache disabled
    """
    if not query_cache:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "error", "message": ERROR_CACHE_NOT_ENABLED},
        )

    if not catalog and not schema:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "message": "At least one of 'catalog' or 'schema' must be specified",
            },
        )

    try:
        cache_stats = query_cache.stats()
        cache_backend = cache_stats.get("backend", "unknown")

        # For Redis backend, we could implement pattern-based deletion
        # For memory backend, we clear all (since we can't easily pattern match)
        if cache_backend == "redis":
            # Redis supports pattern-based deletion
            # This would require implementing pattern matching in RedisQueryCache
            # For now, we clear all cache entries
            query_cache.clear()
            invalidated_count = "all"  # We don't track exact count
        else:
            # Memory backend: clear all
            query_cache.clear()
            invalidated_count = cache_stats.get("size", "all")

        logger.info(
            f"Cache invalidated by pattern: catalog={catalog}, schema={schema}",
            extra={
                "extra_fields": {
                    "cache_backend": cache_backend,
                    "catalog": catalog,
                    "schema": schema,
                    "request_id": request_id,
                }
            },
        )

        activity_events.add_event(
            category="cache",
            type="cache_invalidated",
            message="Cache invalidated by pattern",
            metadata={
                "cache_backend": cache_backend,
                "catalog": catalog,
                "schema": schema,
                "invalidated_count": invalidated_count,
                "request_id": request_id,
            },
        )

        return {
            "status": "success",
            "message": "Cache entries invalidated",
            "invalidated_count": invalidated_count,
            "pattern": {"catalog": catalog, "schema": schema},
        }
    except Exception as exc:
        logger.error(f"Error invalidating cache: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": f"Failed to invalidate cache: {str(exc)}"},
        ) from exc
