"""Query result caching with support for memory and Redis backends."""

import hashlib
import json
import logging
import time
from collections import OrderedDict
from typing import Any, Protocol

from src.core.infrastructure.config import settings

logger = logging.getLogger(__name__)

# Import metrics (optional, won't fail if prometheus_client not available)
try:
    from src.core.monitoring.metrics import (
        cache_hits_total,
        cache_misses_total,
        cache_size,
    )
except ImportError:
    cache_hits_total = None
    cache_misses_total = None
    cache_size = None


class CacheBackend(Protocol):
    """Protocol for cache backends."""

    def get(
        self,
        query: str,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> dict[str, Any] | None:
        """Get cached query result."""
        ...

    def set(
        self,
        query: str,
        result: dict[str, Any],
        catalog: str | None = None,
        schema: str | None = None,
    ) -> None:
        """Cache query result."""
        ...

    def clear(self) -> None:
        """Clear all cached entries."""
        ...

    def stats(self) -> dict[str, Any]:
        """Get cache statistics."""
        ...


class QueryCache:
    """Simple in-memory query result cache with TTL."""

    def __init__(
        self,
        max_size: int = 1000,
        ttl: int = 300,
    ) -> None:
        """
        Initialize query cache.

        Args:
            max_size: Maximum number of cached queries
            ttl: Time to live in seconds
        """
        self.max_size = max_size
        self.ttl = ttl
        self._cache: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._hits = 0
        self._misses = 0

    def _generate_key(
        self,
        query: str,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> str:
        """Generate cache key from query and context."""
        key_data = {
            "query": query,
            "catalog": catalog,
            "schema": schema,
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_str.encode()).hexdigest()

    def get(
        self,
        query: str,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> dict[str, Any] | None:
        """
        Get cached query result.

        Args:
            query: SQL query
            catalog: Optional catalog name
            schema: Optional schema name

        Returns:
            Cached result or None if not found or expired
        """
        key = self._generate_key(query, catalog, schema)

        if key not in self._cache:
            self._misses += 1
            if cache_misses_total:
                cache_misses_total.labels(backend="memory").inc()
            return None

        entry = self._cache[key]

        # Check if entry is expired
        if time.time() - entry["timestamp"] > self.ttl:
            del self._cache[key]
            self._misses += 1
            if cache_misses_total:
                cache_misses_total.labels(backend="memory").inc()
            if cache_size:
                cache_size.labels(backend="memory").set(len(self._cache))
            return None

        # Move to end (LRU)
        self._cache.move_to_end(key)
        self._hits += 1
        if cache_hits_total:
            cache_hits_total.labels(backend="memory").inc()
        result: dict[str, Any] = entry["result"]
        return result

    def set(
        self,
        query: str,
        result: dict[str, Any],
        catalog: str | None = None,
        schema: str | None = None,
    ) -> None:
        """
        Cache query result.

        Args:
            query: SQL query
            result: Query result to cache
            catalog: Optional catalog name
            schema: Optional schema name
        """
        key = self._generate_key(query, catalog, schema)

        # Remove oldest entry if cache is full
        if len(self._cache) >= self.max_size:
            self._cache.popitem(last=False)

        self._cache[key] = {
            "result": result,
            "timestamp": time.time(),
        }

        # Update cache size metric
        if cache_size:
            cache_size.labels(backend="memory").set(len(self._cache))

    def clear(self) -> None:
        """Clear all cached entries."""
        self._cache.clear()
        self._hits = 0
        self._misses = 0

    def stats(self) -> dict[str, Any]:
        """Get cache statistics."""
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0.0

        return {
            "backend": "memory",
            "size": len(self._cache),
            "max_size": self.max_size,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(hit_rate, 2),
            "ttl": self.ttl,
        }


def create_cache_backend() -> CacheBackend | None:
    """
    Create cache backend based on configuration.

    Returns:
        Cache backend instance or None if caching is disabled
    """
    if not settings.query_cache_enabled:
        return None

    # Check user settings for cache TTL
    from src.core.settings.settings_manager import get_preference

    user_cache_ttl = get_preference("system.cache_ttl", None)
    effective_ttl = user_cache_ttl if user_cache_ttl is not None else settings.query_cache_ttl

    backend = settings.query_cache_backend.lower()

    if backend == "redis":
        try:
            from src.core.query.redis_cache import RedisQueryCache

            return RedisQueryCache(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                password=settings.redis_password if settings.redis_password else None,
                ttl=effective_ttl,
            )
        except ImportError:
            logger.warning(
                "Redis backend requested but redis package not available. Falling back to memory cache."
            )
            return QueryCache(
                max_size=settings.query_cache_max_size,
                ttl=effective_ttl,
            )
    elif backend == "memory":
        return QueryCache(
            max_size=settings.query_cache_max_size,
            ttl=effective_ttl,
        )
    else:
        logger.warning(f"Unknown cache backend '{backend}'. Falling back to memory cache.")
        return QueryCache(
            max_size=settings.query_cache_max_size,
            ttl=effective_ttl,
        )


# Global query cache instance
query_cache = create_cache_backend()
