"""Trino client service for SchemaFusion."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Any

from trino.dbapi import Connection

from src.core.infrastructure.config import settings
from src.core.infrastructure.connection_pool import TrinoConnectionPool

logger = logging.getLogger(__name__)


class TrinoClient:
    """Client for interacting with Trino query engine."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        use_pool: bool = True,
    ) -> None:
        """
        Initialize Trino client.

        Args:
            host: Trino coordinator host (defaults to settings)
            port: Trino coordinator port (defaults to settings)
            user: Trino user (defaults to settings)
            use_pool: Whether to use connection pooling (default: True)
        """
        self.host = host or settings.trino_host
        self.port = port or settings.trino_port
        self.user = user or settings.trino_user
        self.use_pool = use_pool

        if use_pool:
            self._pool = TrinoConnectionPool(
                host=self.host,
                port=self.port,
                user=self.user,
                pool_size=settings.connection_pool_size,
            )
        else:
            self._pool = None

    @contextmanager
    def get_connection(
        self,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> Connection:
        """
        Get a Trino connection context manager.

        Uses connection pool if enabled, otherwise creates new connections.

        Args:
            catalog: Optional catalog name
            schema: Optional schema name

        Yields:
            Trino connection
        """
        if self._pool:
            with self._pool.get_connection(catalog=catalog, schema=schema) as conn:
                yield conn
        else:
            # Fallback to direct connection (no pooling)
            import trino  # noqa: PLC0415

            conn = trino.dbapi.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                catalog=catalog,
                schema=schema,
            )
            try:
                yield conn
            finally:
                conn.close()

    def execute_query(
        self,
        query: str,
        catalog: str | None = None,
        schema: str | None = None,
    ) -> list[tuple[Any, ...]]:
        """
        Execute a SQL query and return results.

        Args:
            query: SQL query to execute
            catalog: Optional catalog name
            schema: Optional schema name

        Returns:
            List of result rows as tuples

        Raises:
            Exception: If query execution fails
        """
        with self.get_connection(catalog=catalog, schema=schema) as conn:
            cur = conn.cursor()
            cur.execute(query)
            return cur.fetchall()  # type: ignore[no-any-return]

    def get_catalogs(self) -> list[str]:
        """
        Get list of available catalogs.

        Returns:
            List of catalog names
        """
        try:
            rows = self.execute_query("SHOW CATALOGS")
            return [row[0] for row in rows]
        except Exception as exc:
            logger.error(f"Failed to fetch catalogs: {exc}")
            from src.exceptions.trino import TrinoConnectionError

            raise TrinoConnectionError(
                "Failed to fetch catalogs from Trino",
                details={"error": str(exc)},
            ) from exc

    def get_schemas(self, catalog: str) -> list[str]:
        """
        Get list of schemas for a catalog.

        Args:
            catalog: Catalog name

        Returns:
            List of schema names
        """
        try:
            rows = self.execute_query(f"SHOW SCHEMAS FROM {catalog}")
            return [row[0] for row in rows]
        except Exception as exc:
            logger.error(f"Failed to fetch schemas for catalog {catalog}: {exc}")
            raise

    def get_tables(self, catalog: str, schema: str) -> list[dict[str, Any]]:
        """
        Get list of tables for a catalog and schema.

        Args:
            catalog: Catalog name
            schema: Schema name

        Returns:
            List of table information dictionaries
        """
        try:
            rows = self.execute_query(f"SHOW TABLES FROM {catalog}.{schema}")
            # SHOW TABLES returns table names as single column
            return [{"name": row[0]} for row in rows]
        except Exception as exc:
            logger.error(
                f"Failed to fetch tables for {catalog}.{schema}: {exc}",
            )
            raise

    def get_table_info(self, catalog: str, schema: str, table: str) -> dict[str, Any]:
        """
        Get detailed information about a table.

        Args:
            catalog: Catalog name
            schema: Schema name
            table: Table name

        Returns:
            Dictionary with table information including columns
        """
        try:
            # Get column information
            columns_query = f"DESCRIBE {catalog}.{schema}.{table}"
            column_rows = self.execute_query(columns_query)

            columns = []
            for row in column_rows:
                columns.append(
                    {
                        "name": row[0],
                        "type": row[1],
                        "extra": row[2] if len(row) > 2 else None,
                        "comment": row[3] if len(row) > 3 else None,
                    },
                )

            return {
                "catalog": catalog,
                "schema": schema,
                "table": table,
                "columns": columns,
            }
        except Exception as exc:
            logger.error(
                f"Failed to fetch table info for {catalog}.{schema}.{table}: {exc}",
            )
            raise


# Global Trino client instance
trino_client = TrinoClient()
