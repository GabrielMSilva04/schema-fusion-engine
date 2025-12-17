"""Query execution service for SchemaFusion.

This module provides query execution functionality with validation,
caching, timeout handling, and metrics recording. It can be used
by both API and CLI layers.
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any

from src.core.infrastructure.config import settings
from src.core.monitoring.metrics import (
    errors_total,
    query_duration_seconds,
    query_executions_total,
    query_rows_returned,
)
from src.core.query.query_cache import query_cache
from src.core.query.query_validation import validate_query, validate_sql
from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)


@dataclass
class QueryResult:
    """Result of query execution."""

    query: str
    columns: list[str] | None = None
    rows: list[list[Any]] | None = None
    row_count: int = 0
    execution_time_ms: float = 0.0
    error: str | None = None
    cached: bool = False


def _quote_identifier(identifier: str) -> str:
    """Safely quote a SQL identifier for Trino.

    This escapes any embedded double quotes to prevent breaking out of the
    identifier context and wraps the value in double quotes, which are the
    standard identifier delimiters in Trino/SQL.
    """

    escaped = identifier.replace('"', '""')
    return f'"{escaped}"'


class QueryExecutor:
    """Service for executing SQL queries with validation, caching, and timeout."""

    def __init__(
        self,
        timeout_seconds: float | None = None,
        enable_validation: bool | None = None,
        enable_cache: bool | None = None,
    ) -> None:
        """
        Initialize QueryExecutor.

        Args:
            timeout_seconds: Query timeout in seconds (defaults to settings)
            enable_validation: Enable query validation (defaults to settings)
            enable_cache: Enable query caching (defaults to cache availability)
        """
        self.timeout_seconds = timeout_seconds or (
            settings.query_timeout_seconds if settings.query_timeout_enabled else None
        )
        self.enable_validation = (
            enable_validation
            if enable_validation is not None
            else settings.query_validation_enabled
        )
        self.enable_cache = enable_cache if enable_cache is not None else (query_cache is not None)

    def execute(
        self,
        query: str,
        catalog: str | None = None,
        schema: str | None = None,
        max_rows: int = 1000,
    ) -> QueryResult:
        """
        Execute a SQL query synchronously.

        Args:
            query: SQL query to execute
            catalog: Optional catalog name
            schema: Optional schema name
            max_rows: Maximum number of rows to return

        Returns:
            QueryResult with execution results
        """
        start_time = time.perf_counter()

        logger.info(
            f"Query execution started: {query[:100]}...",
            extra={
                "extra_fields": {
                    "query_preview": query[:200],
                    "catalog": catalog,
                    "schema": schema,
                    "max_rows": max_rows,
                    "query_length": len(query),
                }
            },
        )

        try:
            # 1. Validate query
            validation_error = self._validate_query(query)
            if validation_error:
                logger.warning(
                    f"Query validation failed: {validation_error}",
                    extra={
                        "extra_fields": {
                            "validation_error": validation_error,
                            "query_preview": query[:200],
                        }
                    },
                )
                execution_time_ms = (time.perf_counter() - start_time) * 1000
                return QueryResult(
                    query=query,
                    columns=None,
                    rows=None,
                    row_count=0,
                    execution_time_ms=round(execution_time_ms, 2),
                    error=f"Query validation failed: {validation_error}",
                )

            # 2. Check cache (only for SELECT queries)
            cached_result = None
            if self.enable_cache and query_cache and query.strip().upper().startswith("SELECT"):
                cached_result = query_cache.get(query=query, catalog=catalog, schema=schema)

            if cached_result:
                logger.info(
                    "Query result served from cache",
                    extra={
                        "extra_fields": {
                            "row_count": cached_result.get("row_count", 0),
                            "column_count": len(cached_result.get("columns", [])),
                            "execution_time_ms": cached_result.get("execution_time_ms", 0),
                            "catalog": catalog,
                            "schema": schema,
                            "cached": True,
                        }
                    },
                )
                return QueryResult(
                    query=query,
                    columns=cached_result.get("columns"),
                    rows=cached_result.get("rows"),
                    row_count=cached_result.get("row_count", 0),
                    execution_time_ms=cached_result.get("execution_time_ms", 0.0),
                    error=None,
                    cached=True,
                )

            # 3. Execute query
            columns, rows_list = self._execute_query(query, catalog, schema, max_rows)

            execution_time_ms = (time.perf_counter() - start_time) * 1000
            execution_time_seconds = execution_time_ms / 1000.0

            # 4. Record metrics
            catalog_label = catalog or "unknown"
            query_executions_total.labels(status="success", catalog=catalog_label).inc()
            query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)
            if len(rows_list) > 0:
                query_rows_returned.labels(catalog=catalog_label).observe(len(rows_list))

            result = QueryResult(
                query=query,
                columns=columns,
                rows=rows_list,
                row_count=len(rows_list),
                execution_time_ms=round(execution_time_ms, 2),
                error=None,
                cached=False,
            )

            # 5. Cache result (only for SELECT queries)
            if self.enable_cache and query_cache and query.strip().upper().startswith("SELECT"):
                cache_data = {
                    "query": query,
                    "columns": columns,
                    "rows": rows_list,
                    "row_count": len(rows_list),
                    "execution_time_ms": round(execution_time_ms, 2),
                    "error": None,
                }
                query_cache.set(query=query, result=cache_data, catalog=catalog, schema=schema)

            logger.info(
                f"Query executed successfully: {len(rows_list)} rows returned",
                extra={
                    "extra_fields": {
                        "row_count": len(rows_list),
                        "column_count": len(columns),
                        "execution_time_ms": round(execution_time_ms, 2),
                        "catalog": catalog,
                        "schema": schema,
                        "cached": False,
                    }
                },
            )

            return result

        except TimeoutError:
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            execution_time_seconds = execution_time_ms / 1000.0
            error_message = f"Query execution exceeded timeout of {self.timeout_seconds} seconds"

            logger.warning(
                f"Query timeout after {self.timeout_seconds}s",
                extra={
                    "extra_fields": {
                        "query_preview": query[:200],
                        "timeout_seconds": self.timeout_seconds,
                    }
                },
            )

            # Record error metrics
            catalog_label = catalog or "unknown"
            query_executions_total.labels(status="error", catalog=catalog_label).inc()
            errors_total.labels(type="TimeoutError", endpoint="query").inc()
            query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)

            return QueryResult(
                query=query,
                columns=None,
                rows=None,
                row_count=0,
                execution_time_ms=round(execution_time_ms, 2),
                error=error_message,
            )

        except Exception as exc:
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            execution_time_seconds = execution_time_ms / 1000.0
            error_message = str(exc)
            error_type = type(exc).__name__

            # Record error metrics
            catalog_label = catalog or "unknown"
            query_executions_total.labels(status="error", catalog=catalog_label).inc()
            errors_total.labels(type=error_type, endpoint="query").inc()
            query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)

            logger.error(
                f"Query execution failed: {error_type}",
                exc_info=True,
                extra={
                    "extra_fields": {
                        "error_type": error_type,
                        "error_message": error_message,
                        "execution_time_ms": round(execution_time_ms, 2),
                        "catalog": catalog,
                        "schema": schema,
                        "query_preview": query[:200],
                    }
                },
            )

            return QueryResult(
                query=query,
                columns=None,
                rows=None,
                row_count=0,
                execution_time_ms=round(execution_time_ms, 2),
                error=error_message,
            )

    async def execute_async(
        self,
        query: str,
        catalog: str | None = None,
        schema: str | None = None,
        max_rows: int = 1000,
    ) -> QueryResult:
        """
        Execute a SQL query asynchronously with timeout support.

        Args:
            query: SQL query to execute
            catalog: Optional catalog name
            schema: Optional schema name
            max_rows: Maximum number of rows to return

        Returns:
            QueryResult with execution results
        """
        start_time = time.perf_counter()

        logger.info(
            f"Query execution started: {query[:100]}...",
            extra={
                "extra_fields": {
                    "query_preview": query[:200],
                    "catalog": catalog,
                    "schema": schema,
                    "max_rows": max_rows,
                    "query_length": len(query),
                }
            },
        )

        try:
            # 1. Validate query
            validation_error = self._validate_query(query)
            if validation_error:
                logger.warning(
                    f"Query validation failed: {validation_error}",
                    extra={
                        "extra_fields": {
                            "validation_error": validation_error,
                            "query_preview": query[:200],
                        }
                    },
                )
                execution_time_ms = (time.perf_counter() - start_time) * 1000
                return QueryResult(
                    query=query,
                    columns=None,
                    rows=None,
                    row_count=0,
                    execution_time_ms=round(execution_time_ms, 2),
                    error=f"Query validation failed: {validation_error}",
                )

            # 2. Check cache (only for SELECT queries)
            cached_result = None
            if self.enable_cache and query_cache and query.strip().upper().startswith("SELECT"):
                cached_result = query_cache.get(query=query, catalog=catalog, schema=schema)

            if cached_result:
                logger.info(
                    "Query result served from cache",
                    extra={
                        "extra_fields": {
                            "row_count": cached_result.get("row_count", 0),
                            "column_count": len(cached_result.get("columns", [])),
                            "execution_time_ms": cached_result.get("execution_time_ms", 0),
                            "catalog": catalog,
                            "schema": schema,
                            "cached": True,
                        }
                    },
                )
                return QueryResult(
                    query=query,
                    columns=cached_result.get("columns"),
                    rows=cached_result.get("rows"),
                    row_count=cached_result.get("row_count", 0),
                    execution_time_ms=cached_result.get("execution_time_ms", 0.0),
                    error=None,
                    cached=True,
                )

            # 3. Execute query with timeout
            columns, rows_list = await self._execute_query_async(query, catalog, schema, max_rows)

            execution_time_ms = (time.perf_counter() - start_time) * 1000
            execution_time_seconds = execution_time_ms / 1000.0

            # 4. Record metrics
            catalog_label = catalog or "unknown"
            query_executions_total.labels(status="success", catalog=catalog_label).inc()
            query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)
            if len(rows_list) > 0:
                query_rows_returned.labels(catalog=catalog_label).observe(len(rows_list))

            result = QueryResult(
                query=query,
                columns=columns,
                rows=rows_list,
                row_count=len(rows_list),
                execution_time_ms=round(execution_time_ms, 2),
                error=None,
                cached=False,
            )

            # 5. Cache result (only for SELECT queries)
            if self.enable_cache and query_cache and query.strip().upper().startswith("SELECT"):
                cache_data = {
                    "query": query,
                    "columns": columns,
                    "rows": rows_list,
                    "row_count": len(rows_list),
                    "execution_time_ms": round(execution_time_ms, 2),
                    "error": None,
                }
                query_cache.set(query=query, result=cache_data, catalog=catalog, schema=schema)

            logger.info(
                f"Query executed successfully: {len(rows_list)} rows returned",
                extra={
                    "extra_fields": {
                        "row_count": len(rows_list),
                        "column_count": len(columns),
                        "execution_time_ms": round(execution_time_ms, 2),
                        "catalog": catalog,
                        "schema": schema,
                        "cached": False,
                    }
                },
            )

            return result

        except TimeoutError:
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            execution_time_seconds = execution_time_ms / 1000.0
            error_message = f"Query execution exceeded timeout of {self.timeout_seconds} seconds"

            logger.warning(
                f"Query timeout after {self.timeout_seconds}s",
                extra={
                    "extra_fields": {
                        "query_preview": query[:200],
                        "timeout_seconds": self.timeout_seconds,
                    }
                },
            )

            # Record error metrics
            catalog_label = catalog or "unknown"
            query_executions_total.labels(status="error", catalog=catalog_label).inc()
            errors_total.labels(type="TimeoutError", endpoint="query").inc()
            query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)

            return QueryResult(
                query=query,
                columns=None,
                rows=None,
                row_count=0,
                execution_time_ms=round(execution_time_ms, 2),
                error=error_message,
            )

        except Exception as exc:
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            execution_time_seconds = execution_time_ms / 1000.0
            error_message = str(exc)
            error_type = type(exc).__name__

            # Record error metrics
            catalog_label = catalog or "unknown"
            query_executions_total.labels(status="error", catalog=catalog_label).inc()
            errors_total.labels(type=error_type, endpoint="query").inc()
            query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)

            logger.error(
                f"Query execution failed: {error_type}",
                exc_info=True,
                extra={
                    "extra_fields": {
                        "error_type": error_type,
                        "error_message": error_message,
                        "execution_time_ms": round(execution_time_ms, 2),
                        "catalog": catalog,
                        "schema": schema,
                        "query_preview": query[:200],
                    }
                },
            )

            return QueryResult(
                query=query,
                columns=None,
                rows=None,
                row_count=0,
                execution_time_ms=round(execution_time_ms, 2),
                error=error_message,
            )

    def _validate_query(self, query: str) -> str | None:
        """
        Validate a query.

        Returns:
            Error message if validation fails, None if valid
        """
        if self.enable_validation:
            is_valid, validation_error = validate_query(
                query,
                require_select=settings.query_require_select,
                max_joins=settings.query_max_joins,
                max_subqueries=settings.query_max_subqueries,
                max_unions=settings.query_max_unions,
                max_tables=settings.query_max_tables,
                max_query_length=settings.query_max_length,
            )
            if not is_valid:
                return validation_error
        else:
            # Basic SQL validation (fallback)
            is_valid, validation_error = validate_sql(query)
            if not is_valid:
                # For query endpoint, we allow queries but log warnings when validation is disabled
                # When enhanced validation is enabled, we reject invalid queries
                return None  # Don't fail on basic validation when enhanced is disabled

        return None

    def _execute_query(
        self,
        query: str,
        catalog: str | None,
        schema: str | None,
        max_rows: int,
    ) -> tuple[list[str], list[list[Any]]]:
        """Execute query synchronously."""
        with trino_client.get_connection(catalog=catalog, schema=schema) as conn:
            cur = conn.cursor()

            # Ensure session is scoped to requested catalog/schema when both are provided.
            # When only ``catalog`` is provided, the Trino DB-API connection is already
            # created with that catalog, so we don't issue an extra USE statement.
            if catalog and schema:
                cur.execute(
                    f"USE {_quote_identifier(catalog)}.{_quote_identifier(schema)}"
                )

            # Execute query
            cur.execute(query)

            # Get column names from cursor description
            columns = [desc[0] for desc in cur.description] if cur.description else []

            # Fetch results with max_rows limit
            rows = cur.fetchmany(max_rows)

            # Convert tuples to lists for JSON serialization
            rows_list = [list(row) for row in rows]
            return columns, rows_list

    async def _execute_query_async(
        self,
        query: str,
        catalog: str | None,
        schema: str | None,
        max_rows: int,
    ) -> tuple[list[str], list[list[Any]]]:
        """Execute query asynchronously with timeout support."""
        import concurrent.futures

        def _execute() -> tuple[list[str], list[list[Any]]]:
            with trino_client.get_connection(catalog=catalog, schema=schema) as conn:
                cur = conn.cursor()

                # See comment in _execute_query: catalog-only connections already
                # have their catalog set via the DB-API connection parameters.
                if catalog and schema:
                    cur.execute(
                        f"USE {_quote_identifier(catalog)}.{_quote_identifier(schema)}"
                    )

                # Execute query
                cur.execute(query)

                # Get column names from cursor description
                columns = [desc[0] for desc in cur.description] if cur.description else []

                # Fetch results with max_rows limit
                rows = cur.fetchmany(max_rows)

                # Convert tuples to lists for JSON serialization
                rows_list = [list(row) for row in rows]
                return columns, rows_list

        loop = asyncio.get_event_loop()
        with concurrent.futures.ThreadPoolExecutor() as executor:
            if self.timeout_seconds:
                future = loop.run_in_executor(executor, _execute)
                try:
                    columns, rows_list = await asyncio.wait_for(
                        future, timeout=self.timeout_seconds
                    )
                except TimeoutError:
                    raise TimeoutError(
                        f"Query execution exceeded timeout of {self.timeout_seconds} seconds"
                    )
            else:
                columns, rows_list = await loop.run_in_executor(executor, _execute)

        return columns, rows_list


# Global instance for convenience
query_executor = QueryExecutor()
