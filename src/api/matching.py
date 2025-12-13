"""Schema matching endpoints for SchemaFusion API."""

import logging
import time

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api.models import (
    BatchMatchRequest,
    BatchMatchResponse,
    MatchRequest,
    MatchResponse,
)
from src.core.matching.matching import (
    batch_match_tables,
    clear_match_cache,
    match_tables_with_cache,
)
from src.core.middleware.auth import APIKeyDep

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/fusion", tags=["fusion"])


def get_request_id(request: Request) -> str:
    """Dependency to get request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.post("/match", response_model=MatchResponse)
async def match_schemas(
    request: MatchRequest,
    api_key: APIKeyDep,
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
        result = match_tables_with_cache(
            catalog_a=request.source_catalog,
            schema_a=request.source_schema,
            table_a=request.source_table,
            catalog_b=request.target_catalog,
            schema_b=request.target_schema,
            table_b=request.target_table,
            threshold=request.threshold,
            type_aware=request.type_aware,
            auto_detect_join_keys=request.auto_detect_join_keys,
            use_cache=True,
            instance_based=request.instance_based,
            instance_sample_size=request.instance_sample_size,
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


@router.post("/match/batch", response_model=BatchMatchResponse)
async def batch_match_schemas(
    request: BatchMatchRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> BatchMatchResponse:
    """
    Batch match multiple source tables against multiple target tables.

    This endpoint allows matching multiple table pairs in a single request,
    which is useful for discovering relationships across entire schemas or catalogs.

    Args:
        request: Batch match request with lists of source and target tables

    Returns:
        BatchMatchResponse with all match results

    Example:
        ```json
        {
            "source_tables": [
                {"catalog": "postgres", "schema": "public", "table": "users"},
                {"catalog": "postgres", "schema": "public", "table": "orders"}
            ],
            "target_tables": [
                {"catalog": "mongo", "schema": "testdb", "table": "customers"},
                {"catalog": "mongo", "schema": "testdb", "table": "purchases"}
            ],
            "threshold": 0.8,
            "type_aware": true,
            "auto_detect_join_keys": true
        }
        ```
    """
    start_time = time.perf_counter()

    logger.info(
        f"Batch schema matching started: {len(request.source_tables)} sources × {len(request.target_tables)} targets",
        extra={
            "extra_fields": {
                "source_count": len(request.source_tables),
                "target_count": len(request.target_tables),
                "threshold": request.threshold,
                "type_aware": request.type_aware,
                "auto_detect_join_keys": request.auto_detect_join_keys,
            },
        },
    )

    try:
        results = batch_match_tables(
            source_tables=request.source_tables,
            target_tables=request.target_tables,
            threshold=request.threshold,
            type_aware=request.type_aware,
            auto_detect_join_keys=request.auto_detect_join_keys,
            instance_based=request.instance_based,
            instance_sample_size=request.instance_sample_size,
        )

        execution_time_ms = (time.perf_counter() - start_time) * 1000

        total_matches = sum(r.get("match_count", 0) for r in results)
        successful_matches = len([r for r in results if r.get("match_count", 0) > 0])
        failed_matches = len(request.source_tables) * len(request.target_tables) - len(results)

        logger.info(
            f"Batch schema matching completed: {total_matches} total matches across {len(results)} table pairs",
            extra={
                "extra_fields": {
                    "total_matches": total_matches,
                    "successful_matches": successful_matches,
                    "failed_matches": failed_matches,
                    "execution_time_ms": round(execution_time_ms, 2),
                },
            },
        )

        return BatchMatchResponse(
            results=results,
            total_matches=total_matches,
            successful_matches=successful_matches,
            failed_matches=failed_matches,
        )

    except Exception as exc:
        execution_time_ms = (time.perf_counter() - start_time) * 1000
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Batch schema matching failed: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "execution_time_ms": round(execution_time_ms, 2),
                },
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to perform batch schema matching: {error_message}",
        ) from exc


@router.delete("/match/cache")
async def clear_match_cache_endpoint(
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict[str, str]:
    """
    Clear the match result cache.

    This endpoint allows clearing cached match results, which can be useful
    when table schemas have changed and cached results are stale.

    Returns:
        Dictionary with cache clearing status
    """
    try:
        clear_match_cache()
        logger.info(
            "Match cache cleared",
            extra={
                "extra_fields": {
                    "action": "clear_cache",
                },
            },
        )
        return {
            "status": "success",
            "message": "Match result cache cleared successfully",
        }
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to clear match cache: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                },
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear match cache: {error_message}",
        ) from exc
