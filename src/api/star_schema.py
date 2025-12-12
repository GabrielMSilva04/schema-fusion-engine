"""Star schema API endpoints for SchemaFusion Engine."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.api.models import (
    CreateStarSchemaRequest,
    StarSchemaListResponse,
    StarSchemaQueryRequest,
    StarSchemaResponse,
)
from src.core.middleware.auth import APIKeyDep
from src.core.fusion.star_schema import (
    create_star_schema,
    delete_star_schema,
    generate_star_schema_query,
    get_star_schema,
    list_star_schemas,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/star-schema", tags=["star-schema"])


def get_request_id(request: Request) -> str:
    """Extract request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.post("/create", response_model=StarSchemaResponse)
async def create_star_schema_endpoint(
    request: CreateStarSchemaRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> StarSchemaResponse:
    """
    Create a star schema with fact table and dimensions.

    This endpoint creates a star schema that enables OLAP-style queries
    over fusion views, following EasyBDI 2.0 architecture.

    Args:
        request: Star schema definition with fact table and dimensions

    Returns:
        StarSchemaResponse with creation status and SQL

    Example:
        ```json
        {
            "star_schema": {
                "name": "sales_star_schema",
                "fact_table": {
                    "name": "sales_facts",
                    "source_view": "global_sales_fusion",
                    "measures": [
                        {"name": "total_sales", "aggregation": "SUM", "source_column": "amount"}
                    ],
                    "dimension_keys": ["customer_id", "product_id"]
                },
                "dimensions": [
                    {
                        "name": "customer_dim",
                        "source_view": "global_customers_fusion",
                        "key_column": "customer_id",
                        "attributes": [
                            {"name": "customer_name", "source_column": "name"}
                        ]
                    }
                ]
            }
        }
        ```
    """
    try:
        result = create_star_schema(request.star_schema.model_dump())

        if result["status"] == "error":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"],
            )

        return StarSchemaResponse(
            status=result["status"],
            message=result["message"],
            star_schema_name=result.get("star_schema_name"),
            sql=result.get("sql"),
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Star schema creation failed: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create star schema: {str(exc)}",
        ) from exc


@router.get("/list", response_model=StarSchemaListResponse)
async def list_star_schemas_endpoint(
    api_key: APIKeyDep,
) -> StarSchemaListResponse:
    """
    List all created star schemas.

    Returns:
        ListResponse with all star schema metadata
    """
    try:
        schemas = list_star_schemas()
        return StarSchemaListResponse(star_schemas=schemas)
    except Exception as exc:
        logger.error(f"Failed to list star schemas: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list star schemas: {str(exc)}",
        ) from exc


@router.get("/{star_schema_name}", response_model=dict[str, Any])
async def get_star_schema_endpoint(
    star_schema_name: str,
    api_key: APIKeyDep,
) -> dict[str, Any]:
    """
    Get star schema definition by name.

    Args:
        star_schema_name: Name of the star schema

    Returns:
        Star schema definition
    """
    schema = get_star_schema(star_schema_name)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Star schema '{star_schema_name}' not found",
        )
    return schema


@router.post("/query", response_model=StarSchemaResponse)
async def query_star_schema(
    request: StarSchemaQueryRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> StarSchemaResponse:
    """
    Execute an OLAP-style query on a star schema.

    This generates and executes a query that aggregates measures
    grouped by dimension attributes.

    Args:
        request: Query request with measures, dimensions, and filters

    Returns:
        StarSchemaResponse with query results

    Example:
        ```json
        {
            "star_schema_name": "sales_star_schema",
            "measures": ["total_sales", "order_count"],
            "dimensions": ["customer_name", "product_category"],
            "filters": {"region": "North America"},
            "limit": 100
        }
        ```
    """
    try:
        result = generate_star_schema_query(
            star_schema_name=request.star_schema_name,
            measures=request.measures,
            dimensions=request.dimensions or [],
            filters=request.filters or {},
            limit=request.limit,
        )

        if result["status"] == "error":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"],
            )

        return StarSchemaResponse(
            status=result["status"],
            message=result["message"],
            star_schema_name=result.get("star_schema_name"),
            sql=result.get("sql"),
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Star schema query failed: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute star schema query: {str(exc)}",
        ) from exc


@router.delete("/{star_schema_name}", response_model=StarSchemaResponse)
async def delete_star_schema_endpoint(
    star_schema_name: str,
    api_key: APIKeyDep,
) -> StarSchemaResponse:
    """
    Delete a star schema.

    Args:
        star_schema_name: Name of the star schema to delete

    Returns:
        StarSchemaResponse with deletion status
    """
    try:
        result = delete_star_schema(star_schema_name)

        if result["status"] == "error":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["message"],
            )

        return StarSchemaResponse(
            status=result["status"],
            message=result["message"],
            star_schema_name=star_schema_name,
            sql=None,
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Star schema deletion failed: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete star schema: {str(exc)}",
        ) from exc

