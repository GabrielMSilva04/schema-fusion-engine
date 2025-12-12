"""Schema discovery endpoints for SchemaFusion API."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.core.middleware.auth import APIKeyDep
from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/fusion", tags=["fusion"])


def get_request_id(request: Request) -> str:
    """Dependency to get request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.get("/catalogs")
async def list_catalogs(
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict:
    """
    List all available catalogs (data sources) in Trino.

    Returns:
        Dictionary with list of catalog names
    """
    logger.info("Listing catalogs")

    try:
        catalogs = trino_client.get_catalogs()

        logger.info(
            f"Catalogs listed successfully: {len(catalogs)} found",
            extra={
                "extra_fields": {
                    "catalog_count": len(catalogs),
                }
            },
        )

        return {"catalogs": catalogs, "count": len(catalogs)}
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to list catalogs: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to fetch catalogs: {error_message}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas")
async def list_schemas(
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
    logger.info(f"Listing schemas for catalog: {catalog}")

    try:
        schemas = trino_client.get_schemas(catalog)

        logger.info(
            f"Schemas listed successfully: {len(schemas)} found",
            extra={
                "extra_fields": {
                    "catalog": catalog,
                    "schema_count": len(schemas),
                }
            },
        )

        return {
            "catalog": catalog,
            "schemas": schemas,
            "count": len(schemas),
        }
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to list schemas: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "catalog": catalog,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to fetch schemas for catalog '{catalog}': {error_message}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas/{schema}/tables")
async def list_tables(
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
    table_ref = f"{catalog}.{schema}"
    logger.info(f"Listing tables for: {table_ref}")

    try:
        tables = trino_client.get_tables(catalog, schema)

        logger.info(
            f"Tables listed successfully: {len(tables)} found",
            extra={
                "extra_fields": {
                    "catalog": catalog,
                    "schema": schema,
                    "table_count": len(tables),
                }
            },
        )

        return {
            "catalog": catalog,
            "schema": schema,
            "tables": tables,
            "count": len(tables),
        }
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to list tables: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "catalog": catalog,
                    "schema": schema,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to fetch tables for '{table_ref}': {error_message}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas/{schema}/tables/{table}")
async def get_table_info(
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
    table_ref = f"{catalog}.{schema}.{table}"
    logger.info(f"Fetching table info: {table_ref}")

    try:
        table_info = trino_client.get_table_info(catalog, schema, table)

        logger.info(
            f"Table info fetched successfully: {len(table_info.get('columns', []))} columns",
            extra={
                "extra_fields": {
                    "catalog": catalog,
                    "schema": schema,
                    "table": table,
                    "column_count": len(table_info.get("columns", [])),
                }
            },
        )

        return table_info
    except Exception as exc:
        error_type = type(exc).__name__
        error_message = str(exc)

        logger.error(
            f"Failed to fetch table info: {error_type}",
            exc_info=True,
            extra={
                "extra_fields": {
                    "error_type": error_type,
                    "error_message": error_message,
                    "catalog": catalog,
                    "schema": schema,
                    "table": table,
                }
            },
        )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to fetch table info for '{table_ref}': {error_message}",
        ) from exc
