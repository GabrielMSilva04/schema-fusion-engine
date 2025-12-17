"""Fusion view management endpoints for SchemaFusion API."""

import logging
import time

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.models import (
    CreateViewRequest,
    FusionViewListResponse,
    FusionViewResponse,
    MultiSourceViewRequest,
    ViewResponse,
)
from src.api.utils import get_request_id
from src.core.discovery.discovery import list_tables
from src.core.fusion.fusion import generate_fusion_from_matches, update_fusion_view
from src.core.fusion.fusion_multi_source import generate_multi_source_fusion
from src.core.fusion.view_management import drop_trino_view
from src.core.infrastructure.config import settings
from src.core.middleware.auth import APIKeyDep
from src.core.monitoring.events import activity_events

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/fusion", tags=["fusion"])


@router.post("/create-view", response_model=ViewResponse)
async def create_fusion_view(
    request: CreateViewRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ViewResponse:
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
    start_time = time.perf_counter()

    source_a_ref = (
        f"{request.source_a['catalog']}.{request.source_a['schema']}.{request.source_a['table']}"
    )
    source_b_ref = (
        f"{request.source_b['catalog']}.{request.source_b['schema']}.{request.source_b['table']}"
    )

    logger.info(
        f"Fusion view creation started: {request.view_name}",
        extra={
            "extra_fields": {
                "view_name": request.view_name,
                "source_a": source_a_ref,
                "source_b": source_b_ref,
                "match_count": len(request.matches),
                "join_key_a": request.join_key_a,
                "join_key_b": request.join_key_b,
            }
        },
    )

    try:
        result = generate_fusion_from_matches(
            view_name=request.view_name,
            matches=request.matches,
            source_a=request.source_a,
            source_b=request.source_b,
            join_key_a=request.join_key_a,
            join_key_b=request.join_key_b,
        )

        execution_time_ms = (time.perf_counter() - start_time) * 1000

        if result["status"] == "error":
            logger.error(
                f"Fusion view creation failed: {result['message']}",
                extra={
                    "extra_fields": {
                        "view_name": request.view_name,
                        "error_message": result["message"],
                        "execution_time_ms": round(execution_time_ms, 2),
                    }
                },
            )
            activity_events.add_event(
                category="fusion",
                type="fusion_view_failed",
                message=f"Failed to create fusion view '{request.view_name}'",
                metadata={
                    "view_name": request.view_name,
                    "source_a": source_a_ref,
                    "source_b": source_b_ref,
                    "error": result["message"],
                    "execution_time_ms": round(execution_time_ms, 2),
                    "request_id": request_id,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to create fusion view '{request.view_name}': {result['message']}",
            )

        logger.info(
            f"Fusion view created successfully: {request.view_name}",
            extra={
                "extra_fields": {
                    "view_name": request.view_name,
                    "execution_time_ms": round(execution_time_ms, 2),
                    "sql_length": len(result.get("sql", "")),
                }
            },
        )

        activity_events.add_event(
            category="fusion",
            type="fusion_view_created",
            message=f"Fusion view '{request.view_name}' created",
            metadata={
                "view_name": request.view_name,
                "source_a": source_a_ref,
                "source_b": source_b_ref,
                "execution_time_ms": round(execution_time_ms, 2),
                "request_id": request_id,
            },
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
        execution_time_ms = (time.perf_counter() - start_time) * 1000
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Fusion view creation failed: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "view_name": request.view_name,
                    "execution_time_ms": round(execution_time_ms, 2),
                }
            },
        )

        activity_events.add_event(
            category="fusion",
            type="fusion_view_error",
            message=f"Unexpected error creating fusion view '{request.view_name}'",
            metadata={
                "view_name": request.view_name,
                "error_type": error_type,
                "error_message": error_message,
                "execution_time_ms": round(execution_time_ms, 2),
                "request_id": request_id,
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create fusion view '{request.view_name}': {error_message}",
        ) from exc


@router.post("/create-multi-view", response_model=ViewResponse)
async def create_multi_source_fusion_view(
    request: MultiSourceViewRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ViewResponse:
    """
    Create a federated view that combines data from 3+ sources.

    Generates a Trino view that joins or unions data from multiple tables
    based on schema matching results.

    Args:
        request: Multi-source view request with sources, matches, and join keys

    Returns:
        ViewResponse with creation status and SQL

    Example:
        ```json
        {
            "view_name": "global_customers",
            "sources": [
                {"catalog": "postgres", "schema": "public", "table": "users", "alias": "pg"},
                {"catalog": "mongo", "schema": "testdb", "table": "customers", "alias": "mongo"},
                {"catalog": "kafka", "schema": "default", "table": "user-events", "alias": "kafka"}
            ],
            "matches": [
                {
                    "global": "email",
                    "mappings": [
                        {"source": "pg", "column": "email"},
                        {"source": "mongo", "column": "email"},
                        {"source": "kafka", "column": "user_email"}
                    ]
                }
            ],
            "join_keys": [
                {"source": "pg", "column": "id"},
                {"source": "mongo", "column": "_id"},
                {"source": "kafka", "column": "user_id"}
            ],
            "fusion_type": "join"
        }
        ```
    """
    start_time = time.perf_counter()

    source_refs = [f"{s['catalog']}.{s['schema']}.{s['table']}" for s in request.sources]

    logger.info(
        f"Multi-source fusion view creation started: {request.view_name}",
        extra={
            "extra_fields": {
                "view_name": request.view_name,
                "source_count": len(request.sources),
                "sources": source_refs,
                "match_count": len(request.matches),
                "fusion_type": request.fusion_type,
            }
        },
    )

    try:
        result = generate_multi_source_fusion(
            view_name=request.view_name,
            sources=request.sources,
            matches=request.matches,
            join_keys=request.join_keys,
            fusion_type=request.fusion_type,
            enable_type_coercion=request.enable_type_coercion,
        )

        execution_time_ms = (time.perf_counter() - start_time) * 1000

        if result["status"] == "error":
            logger.error(
                f"Multi-source fusion view creation failed: {result['message']}",
                extra={
                    "extra_fields": {
                        "view_name": request.view_name,
                        "error_message": result["message"],
                        "execution_time_ms": round(execution_time_ms, 2),
                    }
                },
            )
            activity_events.add_event(
                category="fusion",
                type="multi_fusion_view_failed",
                message=(
                    f"Failed to create multi-source fusion view '{request.view_name}'"
                ),
                metadata={
                    "view_name": request.view_name,
                    "source_count": len(request.sources),
                    "error": result["message"],
                    "execution_time_ms": round(execution_time_ms, 2),
                    "request_id": request_id,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Failed to create multi-source fusion view "
                    f"'{request.view_name}': {result['message']}"
                ),
            )

        logger.info(
            f"Multi-source fusion view created successfully: {request.view_name}",
            extra={
                "extra_fields": {
                    "view_name": request.view_name,
                    "execution_time_ms": round(execution_time_ms, 2),
                    "sql_length": len(result.get("sql", "")),
                    "source_count": len(request.sources),
                }
            },
        )

        activity_events.add_event(
            category="fusion",
            type="multi_fusion_view_created",
            message=f"Multi-source fusion view '{request.view_name}' created",
            metadata={
                "view_name": request.view_name,
                "source_count": len(request.sources),
                "execution_time_ms": round(execution_time_ms, 2),
                "request_id": request_id,
            },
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
        execution_time_ms = (time.perf_counter() - start_time) * 1000
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Multi-source fusion view creation failed: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "view_name": request.view_name,
                    "execution_time_ms": round(execution_time_ms, 2),
                }
            },
        )

        activity_events.add_event(
            category="fusion",
            type="multi_fusion_view_error",
            message=(
                f"Unexpected error creating multi-source fusion view '{request.view_name}'"
            ),
            metadata={
                "view_name": request.view_name,
                "error_type": error_type,
                "error_message": error_message,
                "execution_time_ms": round(execution_time_ms, 2),
                "request_id": request_id,
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                f"Failed to create multi-source fusion view "
                f"'{request.view_name}': {error_message}"
            ),
        ) from exc


@router.put("/views/{view_name}", response_model=ViewResponse)
async def update_view(
    view_name: str,
    request: CreateViewRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ViewResponse:
    """
    Update an existing fusion view with new configuration.

    This endpoint allows updating the column mappings, sources, or join conditions
    of an existing view. The view will be replaced with the new configuration.

    Args:
        view_name: Name of the view to update (must match request.view_name)
        request: Create view request with updated configuration

    Returns:
        ViewResponse with update status and SQL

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
    if request.view_name != view_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"View name in path ({view_name}) does not match request body ({request.view_name})",
        )

    start_time = time.perf_counter()

    source_a_ref = (
        f"{request.source_a['catalog']}.{request.source_a['schema']}.{request.source_a['table']}"
    )
    source_b_ref = (
        f"{request.source_b['catalog']}.{request.source_b['schema']}.{request.source_b['table']}"
    )

    logger.info(
        f"Fusion view update started: {view_name}",
        extra={
            "extra_fields": {
                "view_name": view_name,
                "source_a": source_a_ref,
                "source_b": source_b_ref,
                "match_count": len(request.matches),
                "join_key_a": request.join_key_a,
                "join_key_b": request.join_key_b,
            },
        },
    )

    try:
        # Convert matches to mappings format
        mappings = []
        for match in request.matches:
            mappings.append(
                {
                    "global": match.get("source_col"),
                    "source_a": match.get("source_col"),
                    "source_b": match.get("target_col"),
                },
            )

        # Generate join condition
        join_key_a_expr = f"p.{request.join_key_a}"
        join_key_b_expr = f"m.{request.join_key_b}"

        # Handle MongoDB ObjectId casting
        if request.source_b.get("catalog") == "mongo" and request.join_key_b == "_id":
            join_key_a_expr = f"CAST(p.{request.join_key_a} AS VARCHAR)"
            join_key_b_expr = f"CAST(m.{request.join_key_b} AS VARCHAR)"
        elif request.source_a.get("catalog") == "mongo" and request.join_key_a == "_id":
            join_key_a_expr = f"CAST(p.{request.join_key_a} AS VARCHAR)"
            join_key_b_expr = f"CAST(m.{request.join_key_b} AS VARCHAR)"

        join_condition = f"{join_key_a_expr} = {join_key_b_expr}"

        # Update view
        result = update_fusion_view(
            view_name=view_name,
            mappings=mappings,
            source_a=request.source_a,
            source_b=request.source_b,
            join_condition=join_condition,
            enable_type_coercion=True,
        )

        execution_time_ms = (time.perf_counter() - start_time) * 1000

        if result["status"] == "error":
            logger.error(
                f"Fusion view update failed: {result['message']}",
                extra={
                    "extra_fields": {
                        "view_name": view_name,
                        "error_message": result["message"],
                        "execution_time_ms": round(execution_time_ms, 2),
                    },
                },
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to update fusion view '{view_name}': {result['message']}",
            )

        logger.info(
            f"Fusion view updated successfully: {view_name}",
            extra={
                "extra_fields": {
                    "view_name": view_name,
                    "execution_time_ms": round(execution_time_ms, 2),
                    "sql_length": len(result.get("sql", "")),
                },
            },
        )

        return ViewResponse(
            status=result["status"],
            message=result["message"],
            view_name=result.get("view_name") or view_name,
            sql=result["sql"],
        )

    except HTTPException:
        raise
    except Exception as exc:
        execution_time_ms = (time.perf_counter() - start_time) * 1000
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Fusion view update failed: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "view_name": view_name,
                    "execution_time_ms": round(execution_time_ms, 2),
                },
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update fusion view '{view_name}': {error_message}",
        ) from exc


@router.get("/views")
async def list_views(
    api_key: APIKeyDep,
    catalog: str | None = None,
    schema: str | None = None,
    request_id: str = Depends(get_request_id),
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

    logger.info(
        f"Listing views: {catalog}.{schema}",
        extra={
            "extra_fields": {
                "catalog": catalog,
                "schema": schema,
            }
        },
    )

    try:
        # Use discovery module to list tables/views
        # Note: Trino doesn't distinguish between tables and views in SHOW TABLES
        views = list_tables(catalog, schema)

        return {
            "catalog": catalog,
            "schema": schema,
            "views": views,
            "count": len(views),
        }
    except Exception as exc:
        error_message = str(exc)
        logger.error(f"Failed to list views from {catalog}.{schema}: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to list views from {catalog}.{schema}: {error_message}",
        ) from exc


@router.delete("/views/{view_name}")
async def delete_view(
    view_name: str,
    api_key: APIKeyDep,
    catalog: str | None = None,
    schema: str | None = None,
    request_id: str = Depends(get_request_id),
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
    view_ref = f"{catalog}.{schema}.{view_name}"

    logger.info(
        f"Deleting view: {view_ref}",
        extra={
            "extra_fields": {
                "view_name": view_name,
                "catalog": catalog,
                "schema": schema,
            }
        },
    )

    try:
        result = drop_trino_view(view_name, catalog, schema)

        activity_events.add_event(
            category="fusion",
            type="fusion_view_dropped",
            message=f"Fusion view '{view_name}' dropped",
            metadata={
                "view_name": view_name,
                "catalog": catalog,
                "schema": schema,
                "request_id": request_id,
            },
        )

        return result
    except Exception as exc:
        error_message = str(exc)
        logger.error(f"Failed to delete view {view_ref}: {exc}", exc_info=True)
        activity_events.add_event(
            category="fusion",
            type="fusion_view_drop_error",
            message=f"Failed to drop fusion view '{view_name}'",
            metadata={
                "view_name": view_name,
                "catalog": catalog,
                "schema": schema,
                "error_message": error_message,
                "request_id": request_id,
            },
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to drop view {view_ref}: {error_message}",
        ) from exc


@router.get("/global-schemas", response_model=FusionViewListResponse)
async def list_global_schemas(
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> FusionViewListResponse:
    """
    List all persisted global schemas (fusion views).

    Returns all fusion views that have been persisted in the database,
    providing a complete view of the global schema model.

    Returns:
        FusionViewListResponse with list of all fusion views

    Example response:
        ```json
        {
            "views": [
                {
                    "view_name": "global_customers",
                    "fusion_type": "join",
                    "source_count": 2,
                    "sources": [...],
                    "matches": [...],
                    "created_at": "2025-12-12T10:00:00",
                    "updated_at": "2025-12-12T10:00:00"
                }
            ],
            "total": 1
        }
        ```
    """
    try:
        from src.core.fusion.fusion_persistence import list_fusion_views

        views = list_fusion_views()
        logger.info(
            f"Listed {len(views)} global schemas",
            extra={
                "extra_fields": {
                    "total_views": len(views),
                }
            },
        )

        return FusionViewListResponse(views=views, total=len(views))
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to list global schemas: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list global schemas: {error_message}",
        ) from exc


@router.get("/global-schemas/{view_name}", response_model=FusionViewResponse)
async def get_global_schema(
    view_name: str,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> FusionViewResponse:
    """
    Get a specific global schema (fusion view) by name.

    Retrieves the complete metadata for a persisted fusion view,
    including sources, matches, join keys, and generated SQL.

    Args:
        view_name: Name of the fusion view

    Returns:
        FusionViewResponse with complete view metadata

    Example response:
        ```json
        {
            "view_name": "global_customers",
            "fusion_type": "join",
            "source_count": 2,
            "sources": [
                {"catalog": "postgres", "schema": "public", "table": "users"},
                {"catalog": "mongo", "schema": "testdb", "table": "customers"}
            ],
            "matches": [...],
            "join_keys": [...],
            "view_sql": "CREATE OR REPLACE VIEW ...",
            "view_catalog": "memory",
            "view_schema": "default",
            "enable_type_coercion": true,
            "created_at": "2025-12-12T10:00:00",
            "updated_at": "2025-12-12T10:00:00"
        }
        ```
    """
    try:
        from src.core.fusion.fusion_persistence import get_fusion_view

        view = get_fusion_view(view_name)
        if not view:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Global schema '{view_name}' not found",
            )

        logger.info(
            f"Retrieved global schema: {view_name}",
            extra={
                "extra_fields": {
                    "view_name": view_name,
                    "fusion_type": view["fusion_type"],
                }
            },
        )

        return FusionViewResponse(**view)
    except HTTPException:
        raise
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to get global schema: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "view_name": view_name,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get global schema '{view_name}': {error_message}",
        ) from exc


@router.delete("/global-schemas/{view_name}")
async def delete_global_schema(
    view_name: str,
    api_key: APIKeyDep,
    drop_view: bool = True,
    request_id: str = Depends(get_request_id),
) -> dict:
    """
    Delete a global schema (fusion view) from the database.

    This endpoint removes the fusion view metadata from the database.
    Optionally, it can also drop the actual Trino view.

    Args:
        view_name: Name of the fusion view to delete
        drop_view: Whether to also drop the Trino view (default: True)

    Returns:
        Dictionary with deletion status

    Example response:
        ```json
        {
            "status": "success",
            "message": "Global schema 'global_customers' deleted",
            "view_dropped": true
        }
        ```
    """
    try:
        from src.core.fusion.fusion_persistence import delete_fusion_view

        # Delete metadata from database
        result = delete_fusion_view(view_name)
        if result["status"] == "error":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["message"],
            )

        view_dropped = False
        if drop_view:
            # Also drop the Trino view
            try:
                drop_trino_view(view_name)
                view_dropped = True
                logger.info(f"Dropped Trino view: {view_name}")
            except Exception as drop_exc:
                logger.warning(
                    f"Metadata deleted but failed to drop Trino view: {drop_exc}",
                )

        logger.info(
            f"Deleted global schema: {view_name}",
            extra={
                "extra_fields": {
                    "view_name": view_name,
                    "view_dropped": view_dropped,
                }
            },
        )

        return {
            "status": "success",
            "message": f"Global schema '{view_name}' deleted",
            "view_name": view_name,
            "view_dropped": view_dropped,
        }
    except HTTPException:
        raise
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to delete global schema: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "view_name": view_name,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete global schema '{view_name}': {error_message}",
        ) from exc
