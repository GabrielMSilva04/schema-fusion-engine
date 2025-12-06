"""Schema matching endpoints for SchemaFusion API."""

import logging
import time

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api.models import MatchRequest, MatchResponse
from src.core.matching import match_tables

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/fusion", tags=["fusion"])


def get_request_id(request: Request) -> str:
    """Dependency to get request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.post("/match", response_model=MatchResponse)
async def match_schemas(
    request: MatchRequest,
    request_id: str = Depends(get_request_id),
) -> MatchResponse:
    """
    Match columns between two tables across different catalogs.

    Uses Levenshtein distance algorithm to automatically identify
    relationships between columns in different data sources.

    Args:
        request: Match request with source and target table information

    Returns:
        MatchResponse with matched columns and confidence scores

    Example:
        ```json
        {
            "source_catalog": "postgres",
            "source_schema": "public",
            "source_table": "users",
            "target_catalog": "mongo",
            "target_schema": "testdb",
            "target_table": "customers",
            "threshold": 0.8
        }
        ```
    """
    start_time = time.perf_counter()

    source_table = f"{request.source_catalog}.{request.source_schema}.{request.source_table}"
    target_table = f"{request.target_catalog}.{request.target_schema}.{request.target_table}"

    logger.info(
        f"Schema matching started: {source_table} ↔ {target_table}",
        extra={
            "extra_fields": {
                "source_catalog": request.source_catalog,
                "source_schema": request.source_schema,
                "source_table": request.source_table,
                "target_catalog": request.target_catalog,
                "target_schema": request.target_schema,
                "target_table": request.target_table,
                "threshold": request.threshold,
            }
        },
    )

    try:
        result = match_tables(
            catalog_a=request.source_catalog,
            schema_a=request.source_schema,
            table_a=request.source_table,
            catalog_b=request.target_catalog,
            schema_b=request.target_schema,
            table_b=request.target_table,
            threshold=request.threshold,
        )

        execution_time_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            f"Schema matching completed: {result['match_count']} matches found",
            extra={
                "extra_fields": {
                    "match_count": result["match_count"],
                    "source_columns": len(result["source"]["columns"]),
                    "target_columns": len(result["target"]["columns"]),
                    "execution_time_ms": round(execution_time_ms, 2),
                    "threshold": request.threshold,
                }
            },
        )

        return MatchResponse(**result)

    except Exception as exc:
        execution_time_ms = (time.perf_counter() - start_time) * 1000
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Schema matching failed: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "execution_time_ms": round(execution_time_ms, 2),
                    "source_table": source_table,
                    "target_table": target_table,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to match schemas between {source_table} and {target_table}: {error_message}",
        ) from exc

