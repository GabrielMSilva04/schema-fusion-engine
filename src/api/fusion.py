"""Fusion view management endpoints for SchemaFusion API."""

from fastapi import APIRouter, HTTPException, status

from src.api.models import CreateViewRequest, ViewResponse
from src.core.config import settings
from src.core.fusion import generate_fusion_from_matches
from src.core.trino_client import trino_client

router = APIRouter(prefix="/fusion", tags=["fusion"])


@router.post("/create-view", response_model=ViewResponse)
async def create_fusion_view(request: CreateViewRequest) -> ViewResponse:
    """
    Create a federated view that combines data from multiple sources.

    Generates a Trino view that joins or unions data from two tables
    based on schema matching results.

    Args:
        request: Create view request with sources, matches, and join keys

    Returns:
        ViewResponse with creation status and SQL

    Example:
        ```json
        {
            "view_name": "global_customers",
            "source_a": {"catalog": "postgres", "schema": "public", "table": "users"},
            "source_b": {"catalog": "mongo", "schema": "testdb", "table": "customers"},
            "matches": [
                {"source_col": "email", "target_col": "email", "confidence": 1.0},
                {"source_col": "name", "target_col": "name", "confidence": 1.0}
            ],
            "join_key_a": "id",
            "join_key_b": "_id"
        }
        ```
    """
    try:
        result = generate_fusion_from_matches(
            view_name=request.view_name,
            matches=request.matches,
            source_a=request.source_a,
            source_b=request.source_b,
            join_key_a=request.join_key_a,
            join_key_b=request.join_key_b,
        )

        if result["status"] == "error":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"],
            )

        return ViewResponse(
            status=result["status"],
            message=result["message"],
            view_name=result.get("view_name") or request.view_name,
            sql=result["sql"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create view: {str(exc)}",
        ) from exc


@router.get("/views")
async def list_views(
    catalog: str | None = None,
    schema: str | None = None,
) -> dict:
    """
    List all views in a catalog and schema.

    Args:
        catalog: Catalog name (default: from settings, typically 'memory')
        schema: Schema name (default: from settings, typically 'default')

    Returns:
        Dictionary with list of views
    """
    # Use settings defaults if not provided
    catalog = catalog or settings.view_catalog
    schema = schema or settings.view_schema
    try:
        # Trino uses SHOW TABLES to list both tables and views
        views = trino_client.get_tables(catalog, schema)
        # Filter for views if possible, or return all
        # Note: Trino doesn't distinguish between tables and views in SHOW TABLES
        return {
            "catalog": catalog,
            "schema": schema,
            "views": views,
            "count": len(views),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to list views: {str(exc)}",
        ) from exc


@router.delete("/views/{view_name}")
async def delete_view(
    view_name: str,
    catalog: str | None = None,
    schema: str | None = None,
) -> dict:
    """
    Drop a view from Trino.

    Args:
        view_name: Name of the view to drop
        catalog: Catalog name (default: from settings, typically 'memory')
        schema: Schema name (default: from settings, typically 'default')

    Returns:
        Dictionary with deletion status
    """
    # Use settings defaults if not provided
    catalog = catalog or settings.view_catalog
    schema = schema or settings.view_schema
    try:
        drop_sql = f"DROP VIEW IF EXISTS {catalog}.{schema}.{view_name}"
        trino_client.execute_query(drop_sql)
        return {
            "status": "success",
            "message": f"View {catalog}.{schema}.{view_name} dropped successfully",
            "view_name": view_name,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to drop view: {str(exc)}",
        ) from exc

