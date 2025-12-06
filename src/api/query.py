"""Query execution endpoints for SchemaFusion API."""

import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, Request

from src.api.models import QueryRequest, QueryResponse
from src.core.trino_client import trino_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/fusion", tags=["fusion"])


def get_request_id(request: Request) -> str:
    """Dependency to get request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.post("/query", response_model=QueryResponse)
async def execute_query(
    request: QueryRequest,
    request_id: str = Depends(get_request_id),
) -> QueryResponse:
    """
    Execute a SQL query through Trino.

    This endpoint allows executing SQL queries that can span multiple
    catalogs and data sources, enabling data federation and virtualization.

    Args:
        request: Query request containing SQL query and optional parameters

    Returns:
        QueryResponse with results or error information

    Example:
        ```json
        {
            "query": "SELECT * FROM postgres.public.users LIMIT 10",
            "catalog": null,
            "schema": null,
            "max_rows": 1000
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
                "schema": request.schema,
                "max_rows": request.max_rows,
                "query_length": len(request.query),
            }
        },
    )

    try:
        # Execute query via Trino client
        with trino_client.get_connection(
            catalog=request.catalog,
            schema=request.schema,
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

            execution_time_ms = (time.perf_counter() - start_time) * 1000

            logger.info(
                f"Query executed successfully: {len(rows_list)} rows returned",
                extra={
                    "extra_fields": {
                        "row_count": len(rows_list),
                        "column_count": len(columns),
                        "execution_time_ms": round(execution_time_ms, 2),
                        "catalog": request.catalog,
                        "schema": request.schema,
                    }
                },
            )

            return QueryResponse(
                query=request.query,
                columns=columns,
                rows=rows_list,
                row_count=len(rows_list),
                execution_time_ms=round(execution_time_ms, 2),
                error=None,
            )

    except Exception as exc:
        execution_time_ms = (time.perf_counter() - start_time) * 1000
        error_message = str(exc)
        error_type = type(exc).__name__

        logger.error(
            f"Query execution failed: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "execution_time_ms": round(execution_time_ms, 2),
                    "catalog": request.catalog,
                    "schema": request.schema,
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

