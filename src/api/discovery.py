"""Schema discovery endpoints for SchemaFusion API."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.core.discovery.discovery import (
    get_table_info,
    list_catalogs,
    list_schemas,
    list_tables,
)
from src.core.middleware.auth import APIKeyDep

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/fusion", tags=["fusion"])


def get_request_id(request: Request) -> str:
    """Dependency to get request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.get("/catalogs")
async def list_catalogs_endpoint(
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict:
    """
    List all available catalogs (data sources) in Trino.

    Returns:
        Dictionary with list of catalog names
    """
    try:
        catalogs = list_catalogs()
        return {"catalogs": catalogs, "count": len(catalogs)}
    except Exception as exc:
        error_message = str(exc)
        logger.error(f"Failed to list catalogs: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to fetch catalogs: {error_message}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas")
async def list_schemas_endpoint(
    catalog: str,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict:
    """
    List all schemas for a specific catalog.

    Args:
        catalog: Catalog name

    Returns:
        Dictionary with list of schema names
    """
    try:
        schemas = list_schemas(catalog)
        return {
            "catalog": catalog,
            "schemas": schemas,
            "count": len(schemas),
        }
    except Exception as exc:
        error_message = str(exc)
        logger.error(f"Failed to list schemas for catalog '{catalog}': {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to fetch schemas for catalog '{catalog}': {error_message}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas/{schema}/tables")
async def list_tables_endpoint(
    catalog: str,
    schema: str,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict:
    """
    List all tables in a specific catalog and schema.

    Args:
        catalog: Catalog name
        schema: Schema name

    Returns:
        Dictionary with list of table information
    """
    try:
        tables = list_tables(catalog, schema)
        return {
            "catalog": catalog,
            "schema": schema,
            "tables": tables,
            "count": len(tables),
        }
    except Exception as exc:
        error_message = str(exc)
        table_ref = f"{catalog}.{schema}"
        logger.error(f"Failed to list tables for '{table_ref}': {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to fetch tables for '{table_ref}': {error_message}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas/{schema}/tables/{table}")
async def get_table_info_endpoint(
    catalog: str,
    schema: str,
    table: str,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict:
    """
    Get detailed information about a specific table.

    Args:
        catalog: Catalog name
        schema: Schema name
        table: Table name

    Returns:
        Dictionary with table information including columns
    """
    try:
        table_info = get_table_info(catalog, schema, table)
        return table_info
    except Exception as exc:
        error_message = str(exc)
        table_ref = f"{catalog}.{schema}.{table}"
        logger.error(f"Failed to fetch table info for '{table_ref}': {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to fetch table info for '{table_ref}': {error_message}",
        ) from exc
