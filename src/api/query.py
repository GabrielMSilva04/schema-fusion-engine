"""Query execution endpoints for SchemaFusion API."""

import asyncio
import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api.models import QueryRequest, QueryResponse
from src.core.fusion.fusion import validate_sql
from src.core.infrastructure.config import settings
from src.core.middleware.auth import APIKeyDep
from src.core.monitoring.metrics import (
    errors_total,
    query_duration_seconds,
    query_executions_total,
    query_rows_returned,
)
from src.core.query.query_cache import query_cache
from src.core.query.query_validation import validate_query
from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/fusion", tags=["fusion"])


def get_request_id(request: Request) -> str:
    """Dependency to get request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.post(
    "/query",
    response_model=QueryResponse,
    summary="Execute SQL query",
    description="Execute a SQL query through Trino across multiple data sources.",
    responses={
        200: {
            "description": "Query executed successfully",
            "content": {
                "application/json": {
                    "examples": {
                        "success": {
                            "summary": "Successful query execution",
                            "value": {
                                "query": "SELECT * FROM postgres.public.users LIMIT 10",
                                "columns": ["id", "name", "email"],
                                "rows": [
                                    [1, "Alice", "alice@example.com"],
                                    [2, "Bob", "bob@example.com"],
                                ],
                                "row_count": 2,
                                "execution_time_ms": 45.2,
                                "error": None,
                            },
                        },
                        "error": {
                            "summary": "Query execution error",
                            "value": {
                                "query": "SELECT * FROM nonexistent.table",
                                "columns": None,
                                "rows": None,
                                "row_count": 0,
                                "execution_time_ms": 12.5,
                                "error": "Table 'nonexistent.table' does not exist",
                            },
                        },
                        "validation_error": {
                            "summary": "Query validation failed",
                            "value": {
                                "query": "DELETE FROM users",
                                "columns": None,
                                "rows": None,
                                "row_count": 0,
                                "execution_time_ms": 0,
                                "error": "Query validation failed: Query must start with one of: SELECT",
                            },
                        },
                    }
                }
            },
        },
        408: {
            "description": "Query timeout",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Query execution exceeded timeout of 300 seconds",
                    }
                }
            },
        },
    },
)
async def execute_query(
    request: QueryRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> QueryResponse:
    """
    Execute a SQL query through Trino.

    This endpoint allows executing SQL queries that can span multiple
    catalogs and data sources, enabling data federation and virtualization.

    **Features:**
    - Query validation (complexity limits, SELECT-only enforcement)
    - Query result caching (configurable backend: memory or Redis)
    - Query timeout protection
    - Automatic type coercion for UNION ALL operations

    **Request Body:**
    - `query` (required): SQL query string (SELECT statements only by default)
    - `catalog` (optional): Default catalog for the query
    - `schema` (optional): Default schema for the query
    - `max_rows` (optional): Maximum number of rows to return (default: 1000, max: 10000)

    **Response:**
    - `query`: The executed query
    - `columns`: List of column names
    - `rows`: Query results as array of arrays
    - `row_count`: Number of rows returned
    - `execution_time_ms`: Query execution time in milliseconds
    - `error`: Error message if query failed (null on success)

    **Examples:**

    Simple query:
    ```json
    {
        "query": "SELECT * FROM postgres.public.users LIMIT 10",
        "max_rows": 100
    }
    ```

    Query with catalog/schema:
    ```json
    {
        "query": "SELECT id, name FROM users WHERE active = true",
        "catalog": "postgres",
        "schema": "public",
        "max_rows": 1000
    }
    ```

    Cross-catalog query:
    ```json
    {
        "query": "SELECT u.id, u.name, o.total FROM postgres.public.users u JOIN mongo.testdb.orders o ON u.id = o.user_id",
        "max_rows": 500
    }
    ```
    """
    start_time = time.perf_counter()

    logger.info(
        f"Query execution started: {request.query[:100]}...",
        extra={
            "extra_fields": {
                "query_preview": request.query[:200],
                "catalog": request.catalog,
                "schema": request.schema_name,
                "max_rows": request.max_rows,
                "query_length": len(request.query),
            }
        },
    )

    try:
        # Enhanced query validation (if enabled)
        if settings.query_validation_enabled:
            is_valid, validation_error = validate_query(
                request.query,
                require_select=settings.query_require_select,
                max_joins=settings.query_max_joins,
                max_subqueries=settings.query_max_subqueries,
                max_unions=settings.query_max_unions,
                max_tables=settings.query_max_tables,
                max_query_length=settings.query_max_length,
            )
            if not is_valid:
                logger.warning(
                    f"Query validation failed: {validation_error}",
                    extra={
                        "extra_fields": {
                            "validation_error": validation_error,
                            "query_preview": request.query[:200],
                        }
                    },
                )
                return QueryResponse(
                    query=request.query,
                    columns=None,
                    rows=None,
                    row_count=0,
                    execution_time_ms=0,
                    error=f"Query validation failed: {validation_error}",
                )
        else:
            # Basic SQL validation (fallback)
            is_valid, validation_error = validate_sql(request.query)
            if not is_valid:
                logger.warning(
                    f"SQL validation failed: {validation_error}",
                    extra={
                        "extra_fields": {
                            "validation_error": validation_error,
                            "query_preview": request.query[:200],
                        }
                    },
                )
                # For query endpoint, we allow queries but log warnings when validation is disabled
                # When enhanced validation is enabled, we reject invalid queries

        # Check cache first (only for SELECT queries)
        cached_result = None
        if query_cache and request.query.strip().upper().startswith("SELECT"):
            cached_result = query_cache.get(
                query=request.query,
                catalog=request.catalog,
                schema=request.schema_name,
            )

        if cached_result:
            logger.info(
                "Query result served from cache",
                extra={
                    "extra_fields": {
                        "row_count": cached_result.get("row_count", 0),
                        "column_count": len(cached_result.get("columns", [])),
                        "execution_time_ms": cached_result.get("execution_time_ms", 0),
                        "catalog": request.catalog,
                        "schema": request.schema_name,
                        "cached": True,
                    }
                },
            )
            return QueryResponse(**cached_result)

        # Execute query via Trino client with timeout
        async def execute_query_async() -> tuple[list[str], list[list[Any]]]:
            """Execute query in a thread pool to allow timeout."""
            import concurrent.futures

            def _execute() -> tuple[list[str], list[list[Any]]]:
                with trino_client.get_connection(
                    catalog=request.catalog,
                    schema=request.schema_name,
                ) as conn:
                    cur = conn.cursor()

                    # Execute query
                    cur.execute(request.query)

                    # Get column names from cursor description
                    columns = [desc[0] for desc in cur.description] if cur.description else []

                    # Fetch results with max_rows limit
                    rows = cur.fetchmany(request.max_rows)

                    # Convert tuples to lists for JSON serialization
                    rows_list = [list(row) for row in rows]
                    return columns, rows_list

            loop = asyncio.get_event_loop()
            with concurrent.futures.ThreadPoolExecutor() as executor:
                if settings.query_timeout_enabled:
                    future = loop.run_in_executor(executor, _execute)
                    try:
                        columns, rows_list = await asyncio.wait_for(
                            future,
                            timeout=settings.query_timeout_seconds,
                        )
                    except TimeoutError:
                        logger.warning(
                            f"Query timeout after {settings.query_timeout_seconds}s",
                            extra={
                                "extra_fields": {
                                    "query_preview": request.query[:200],
                                    "timeout_seconds": settings.query_timeout_seconds,
                                }
                            },
                        )
                        raise HTTPException(
                            status_code=status.HTTP_408_REQUEST_TIMEOUT,
                            detail=f"Query execution exceeded timeout of {settings.query_timeout_seconds} seconds",
                        )
                else:
                    columns, rows_list = await loop.run_in_executor(executor, _execute)

            return columns, rows_list

        columns, rows_list = await execute_query_async()

        execution_time_ms = (time.perf_counter() - start_time) * 1000
        execution_time_seconds = execution_time_ms / 1000.0

        # Record metrics
        catalog_label = request.catalog or "unknown"
        query_executions_total.labels(status="success", catalog=catalog_label).inc()
        query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)
        if len(rows_list) > 0:  # Only record if rows were returned
            query_rows_returned.labels(catalog=catalog_label).observe(len(rows_list))

        response = QueryResponse(
            query=request.query,
            columns=columns,
            rows=rows_list,
            row_count=len(rows_list),
            execution_time_ms=round(execution_time_ms, 2),
            error=None,
        )

        # Cache result (only for SELECT queries)
        if query_cache and request.query.strip().upper().startswith("SELECT"):
            cache_data = {
                "query": request.query,
                "columns": columns,
                "rows": rows_list,
                "row_count": len(rows_list),
                "execution_time_ms": round(execution_time_ms, 2),
                "error": None,
            }
            query_cache.set(
                query=request.query,
                result=cache_data,
                catalog=request.catalog,
                schema=request.schema_name,
            )

        logger.info(
            f"Query executed successfully: {len(rows_list)} rows returned",
            extra={
                "extra_fields": {
                    "row_count": len(rows_list),
                    "column_count": len(columns),
                    "execution_time_ms": round(execution_time_ms, 2),
                    "catalog": request.catalog,
                    "schema": request.schema_name,
                    "cached": False,
                }
            },
        )

        return response

    except Exception as exc:
        execution_time_ms = (time.perf_counter() - start_time) * 1000
        execution_time_seconds = execution_time_ms / 1000.0
        error_message = str(exc)
        error_type = type(exc).__name__

        # Record error metrics
        catalog_label = request.catalog or "unknown"
        query_executions_total.labels(status="error", catalog=catalog_label).inc()
        errors_total.labels(type=error_type, endpoint="/fusion/query").inc()
        query_duration_seconds.labels(catalog=catalog_label).observe(execution_time_seconds)

        logger.error(
            f"Query execution failed: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "execution_time_ms": round(execution_time_ms, 2),
                    "catalog": request.catalog,
                    "schema": request.schema_name,
                    "query_preview": request.query[:200],
                }
            },
        )

        # Return error response instead of raising HTTPException
        # This allows the client to see the error in the response
        return QueryResponse(
            query=request.query,
            columns=None,
            rows=None,
            row_count=0,
            execution_time_ms=round(execution_time_ms, 2),
            error=error_message,
        )
