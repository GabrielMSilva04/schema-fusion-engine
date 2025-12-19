"""Redis-backed query result cache."""

import hashlib
import json
import logging
from typing import Any

import redis
from redis.exceptions import ConnectionError, RedisError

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


class RedisQueryCache:
    """Redis-backed query result cache with TTL."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        db: int | None = None,
        password: str | None = None,
        ttl: int = 300,
        key_prefix: str = "schemafusion:query:",
    ) -> None:
        """
        Initialize Redis query cache.

        Args:
            host: Redis host (defaults to settings)
            port: Redis port (defaults to settings)
            db: Redis database number (defaults to settings)
            password: Redis password (defaults to settings)
            ttl: Time to live in seconds
            key_prefix: Prefix for cache keys
        """
        self.host = host or settings.redis_host
        self.port = port or settings.redis_port
        self.db = db or settings.redis_db
        self.password = password or settings.redis_password
        self.ttl = ttl
        self.key_prefix = key_prefix
        self._hits = 0
        self._misses = 0
        self._connection_errors = 0

        # Initialize Redis connection
        try:
            self._redis = redis.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                password=self.password if self.password else None,
                socket_connect_timeout=settings.redis_socket_connect_timeout,
                decode_responses=True,
                socket_keepalive=True,
            )
            # Test connection
            self._redis.ping()
            logger.info(f"Redis cache connected: {self.host}:{self.port}/{self.db}")
        except (ConnectionError, RedisError, Exception) as exc:
            logger.warning(f"Redis cache connection failed: {exc}. Cache will be disabled.")
            self._redis = None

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
        key_hash = hashlib.sha256(key_str.encode()).hexdigest()
        return f"{self.key_prefix}{key_hash}"

    def _is_connected(self) -> bool:
        """Check if Redis connection is available."""
        if self._redis is None:
            return False
        try:
            self._redis.ping()
            return True
        except (ConnectionError, RedisError):
            self._connection_errors += 1
            return False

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
        if not self._is_connected():
            self._misses += 1
            return None

        try:
            key = self._generate_key(query, catalog, schema)
            cached_data = self._redis.get(key)

            if cached_data is None:
                self._misses += 1
                if cache_misses_total:
                    cache_misses_total.labels(backend="redis").inc()
                return None

            # Deserialize JSON
            # Type check: cached_data is str when decode_responses=True
            if not isinstance(cached_data, (str, bytes, bytearray)):
                self._misses += 1
                return None
            result: dict[str, Any] = json.loads(cached_data)
            self._hits += 1
            if cache_hits_total:
                cache_hits_total.labels(backend="redis").inc()
            return result

        except (json.JSONDecodeError, RedisError) as exc:
            logger.warning(f"Error retrieving from Redis cache: {exc}")
            self._misses += 1
            return None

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
        if not self._is_connected():
            return

        try:
            key = self._generate_key(query, catalog, schema)
            # Serialize to JSON
            cached_data = json.dumps(result)
            # Store with TTL
            self._redis.setex(key, self.ttl, cached_data)

        except (TypeError, ValueError, RedisError) as exc:
            logger.warning(f"Error storing in Redis cache: {exc}")

    def clear(self) -> None:
        """Clear all cached entries with the key prefix."""
        if not self._is_connected():
            return

        try:
            # Find all keys with prefix
            pattern = f"{self.key_prefix}*"
            keys = self._redis.keys(pattern)
            if keys and isinstance(keys, list):
                self._redis.delete(*keys)
                logger.info(f"Cleared {len(keys)} cache entries from Redis")
            self._hits = 0
            self._misses = 0
            self._connection_errors = 0
        except RedisError as exc:
            logger.warning(f"Error clearing Redis cache: {exc}")

    def stats(self) -> dict[str, Any]:
        """Get cache statistics."""
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0.0

        # Get Redis info if connected
        redis_info = {}
        if self._is_connected():
            try:
                redis_info = {
                    "connected": True,
                    "host": self.host,
                    "port": self.port,
                    "db": self.db,
                }
                # Count keys with prefix
                pattern = f"{self.key_prefix}*"
                keys = self._redis.keys(pattern)
                key_count = len(keys) if isinstance(keys, list) else 0
                redis_info["key_count"] = key_count
                # Update cache size metric
                if cache_size:
                    cache_size.labels(backend="redis").set(key_count)
            except RedisError:
                redis_info = {"connected": False}
        else:
            redis_info = {"connected": False}

        return {
            "backend": "redis",
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(hit_rate, 2),
            "ttl": self.ttl,
            "connection_errors": self._connection_errors,
            "redis": redis_info,
        }
