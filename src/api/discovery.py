"""Schema discovery endpoints for SchemaFusion API."""

from fastapi import APIRouter, HTTPException, status

from src.core.trino_client import trino_client

router = APIRouter(prefix="/fusion", tags=["fusion"])


@router.get("/catalogs")
async def list_catalogs() -> dict:
    """
    List all available catalogs (data sources) in Trino.

    Returns:
        Dictionary with list of catalog names
    """
    try:
        catalogs = trino_client.get_catalogs()
        return {"catalogs": catalogs, "count": len(catalogs)}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to fetch catalogs: {str(exc)}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas")
async def list_schemas(catalog: str) -> dict:
    """
    List all schemas for a specific catalog.

    Args:
        catalog: Catalog name

    Returns:
        Dictionary with list of schema names
    """
    try:
        schemas = trino_client.get_schemas(catalog)
        return {
            "catalog": catalog,
            "schemas": schemas,
            "count": len(schemas),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to fetch schemas for catalog '{catalog}': {str(exc)}",
        ) from exc


@router.get("/catalogs/{catalog}/schemas/{schema}/tables")
async def list_tables(catalog: str, schema: str) -> dict:
    """
    List all tables in a specific catalog and schema.

    Args:
        catalog: Catalog name
        schema: Schema name

    Returns:
        Dictionary with list of table information
    """
    try:
        tables = trino_client.get_tables(catalog, schema)
        return {
            "catalog": catalog,
            "schema": schema,
            "tables": tables,
            "count": len(tables),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Failed to fetch tables for '{catalog}.{schema}': {str(exc)}"
            ),
        ) from exc


@router.get("/catalogs/{catalog}/schemas/{schema}/tables/{table}")
async def get_table_info(catalog: str, schema: str, table: str) -> dict:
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
        table_info = trino_client.get_table_info(catalog, schema, table)
        return table_info
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Failed to fetch table info for '{catalog}.{schema}.{table}':"
                f" {str(exc)}"
            ),
        ) from exc

