"""Connection pool for Trino connections."""

import logging
import threading
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import trino
from trino.dbapi import Connection

logger = logging.getLogger(__name__)

# Import metrics (optional, won't fail if prometheus_client not available)
try:
    from src.core.monitoring.metrics import (
        connection_pool_available,
        connection_pool_created_total,
        connection_pool_size,
    )
except ImportError:
    connection_pool_size = None
    connection_pool_available = None
    connection_pool_created_total = None


@dataclass
class PooledConnection:
    """Connection wrapper that tracks catalog/schema context."""

    conn: Connection
    catalog: str | None
    schema: str | None


class TrinoConnectionPool:
    """Simple connection pool for Trino connections."""

    def __init__(
        self,
        host: str,
        port: int,
        user: str,
        pool_size: int = 5,
    ) -> None:
        """
        Initialize connection pool.

        Args:
            host: Trino coordinator host
            port: Trino coordinator port
            user: Trino user
            pool_size: Maximum number of connections in pool
        """
        self.host = host
        self.port = port
        self.user = user
        self.pool_size = pool_size
        self._pool: deque[PooledConnection] = deque(maxlen=pool_size)
        self._lock = threading.Lock()
        self._created = 0

    def _create_connection(
        self,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> PooledConnection:
        """Create a new Trino connection bound to a catalog/schema."""
        conn = trino.dbapi.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            catalog=catalog,
            schema=schema,
        )
        return PooledConnection(conn=conn, catalog=catalog, schema=schema)

    @contextmanager
    def get_connection(
        self,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> Connection:
        """
        Get a connection from the pool.

        Args:
            catalog: Optional catalog name
            schema: Optional schema name

        Yields:
            Trino connection
        """
        pooled: PooledConnection | None = None

        # Try to find a connection with matching catalog/schema
        with self._lock:
            if self._pool:
                temp: deque[PooledConnection] = deque()
                while self._pool:
                    candidate = self._pool.popleft()
                    if candidate.catalog == catalog and candidate.schema == schema:
                        pooled = candidate
                        break
                    temp.append(candidate)
                # Return unused connections to the pool preserving original FIFO order
                if temp:
                    self._pool.extendleft(reversed(temp))

                # Health check the selected connection
                if pooled is not None:
                    try:
                        pooled.conn.cursor()
                    except Exception:
                        logger.debug("Connection from pool is dead, creating new one")
                        pooled = None

        # Create new connection if no suitable pooled connection
        if pooled is None:
            pooled = self._create_connection(catalog=catalog, schema=schema)
            with self._lock:
                self._created += 1
                if connection_pool_created_total:
                    connection_pool_created_total.inc()

        try:
            yield pooled.conn
        finally:
            # Return connection to pool if it's still valid
            try:
                pooled.conn.cursor()  # Health check
                with self._lock:
                    if len(self._pool) < self.pool_size:
                        # Reuse the existing pooled wrapper to avoid extra allocations,
                        # updating its catalog/schema context to reflect this usage.
                        pooled.catalog = catalog
                        pooled.schema = schema
                        self._pool.append(pooled)
                    else:
                        # Pool is full, close connection
                        pooled.conn.close()
            except Exception:
                # Connection is dead, don't return to pool
                logger.debug("Connection is dead, not returning to pool")
                try:
                    pooled.conn.close()
                except Exception:
                    pass

    def close_all(self) -> None:
        """Close all connections in the pool."""
        with self._lock:
            while self._pool:
                conn = self._pool.popleft()
                try:
                    conn.conn.close()
                except Exception:
                    pass
            self._pool.clear()

    def stats(self) -> dict[str, Any]:
        """Get pool statistics."""
        with self._lock:
            available = len(self._pool)
            # Update metrics
            if connection_pool_size:
                connection_pool_size.set(self.pool_size)
            if connection_pool_available:
                connection_pool_available.set(available)
            return {
                "pool_size": self.pool_size,
                "available": available,
                "created": self._created,
            }
