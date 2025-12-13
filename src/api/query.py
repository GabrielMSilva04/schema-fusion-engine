"""Query execution endpoints for SchemaFusion API."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api.models import QueryRequest, QueryResponse
from src.core.middleware.auth import APIKeyDep
from src.core.query.query_executor import query_executor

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
    try:
        # Use QueryExecutor to handle all orchestration
        result = await query_executor.execute_async(
            query=request.query,
            catalog=request.catalog,
            schema=request.schema_name,
            max_rows=request.max_rows,
        )

        # Convert QueryResult to QueryResponse
        # Handle timeout errors specially
        if result.error and "timeout" in result.error.lower():
            raise HTTPException(
                status_code=status.HTTP_408_REQUEST_TIMEOUT,
                detail=result.error,
            )

        return QueryResponse(
            query=result.query,
            columns=result.columns,
            rows=result.rows,
            row_count=result.row_count,
            execution_time_ms=result.execution_time_ms,
            error=result.error,
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Unexpected error in query endpoint: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(exc)}",
        ) from exc
