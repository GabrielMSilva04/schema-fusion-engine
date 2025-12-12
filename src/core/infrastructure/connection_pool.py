"""Connection pool for Trino connections."""

import logging
import threading
from collections import deque
from contextlib import contextmanager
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
        self._pool: deque[Connection] = deque(maxlen=pool_size)
        self._lock = threading.Lock()
        self._created = 0

    def _create_connection(
        self,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> Connection:
        """Create a new Trino connection."""
        return trino.dbapi.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            catalog=catalog,
            schema=schema,
        )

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
        conn: Connection | None = None

        # Try to get connection from pool
        with self._lock:
            if self._pool:
                conn = self._pool.popleft()
                # Check if connection is still valid
                try:
                    # Simple health check - try to get a cursor
                    conn.cursor()
                except Exception:
                    # Connection is dead, create new one
                    logger.debug("Connection from pool is dead, creating new one")
                    conn = None

        # Create new connection if pool is empty or connection is dead
        if conn is None:
            conn = self._create_connection(catalog=catalog, schema=schema)
            with self._lock:
                self._created += 1
                if connection_pool_created_total:
                    connection_pool_created_total.inc()

        try:
            yield conn
        finally:
            # Return connection to pool if it's still valid
            try:
                conn.cursor()  # Health check
                with self._lock:
                    if len(self._pool) < self.pool_size:
                        self._pool.append(conn)
                    else:
                        # Pool is full, close connection
                        conn.close()
            except Exception:
                # Connection is dead, don't return to pool
                logger.debug("Connection is dead, not returning to pool")
                try:
                    conn.close()
                except Exception:
                    pass

    def close_all(self) -> None:
        """Close all connections in the pool."""
        with self._lock:
            while self._pool:
                conn = self._pool.popleft()
                try:
                    conn.close()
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

