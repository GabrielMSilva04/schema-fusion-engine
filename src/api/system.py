"""System endpoints for SchemaFusion API."""

from typing import Any

from fastapi import APIRouter

from src.core.config import settings
from src.core.query_cache import query_cache
from src.core.trino_client import trino_client

router = APIRouter(tags=["system"])


@router.get("/health")
async def health() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "schemafusion-api"}


@router.get("/stats")
async def stats() -> dict:
    """Get system statistics including cache and connection pool stats."""
    stats_data: dict[str, Any] = {
        "service": "schemafusion-api",
        "version": "0.9.0",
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
        "connection_pool_size": settings.connection_pool_size,
    }

    return stats_data
