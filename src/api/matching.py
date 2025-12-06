"""Schema matching endpoints for SchemaFusion API."""

from fastapi import APIRouter, HTTPException, status

from src.api.models import MatchRequest, MatchResponse
from src.core.matching import match_tables

router = APIRouter(prefix="/fusion", tags=["fusion"])


@router.post("/match", response_model=MatchResponse)
async def match_schemas(request: MatchRequest) -> MatchResponse:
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
        return MatchResponse(**result)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to match schemas: {str(exc)}",
        ) from exc

