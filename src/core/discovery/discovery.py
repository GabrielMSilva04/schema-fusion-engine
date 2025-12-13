"""Schema discovery service for SchemaFusion.

This module provides discovery functionality for browsing catalogs,
schemas, tables, and table metadata. It can be used by both API
and CLI layers.
"""

import logging
from typing import Any

from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)


def list_catalogs() -> list[str]:
    """
    List all available catalogs (data sources) in Trino.

    Returns:
        List of catalog names

    Raises:
        Exception: If catalog listing fails
    """
    logger.info("Listing catalogs")
    try:
        catalogs = trino_client.get_catalogs()
        logger.info(f"Catalogs listed successfully: {len(catalogs)} found")
        return catalogs
    except Exception as exc:
        logger.error(f"Failed to list catalogs: {exc}", exc_info=True)
        raise


def list_schemas(catalog: str) -> list[str]:
    """
    List all schemas for a specific catalog.

    Args:
        catalog: Catalog name

    Returns:
        List of schema names

    Raises:
        Exception: If schema listing fails
    """
    logger.info(f"Listing schemas for catalog: {catalog}")
    try:
        schemas = trino_client.get_schemas(catalog)
        logger.info(f"Schemas listed successfully: {len(schemas)} found for catalog '{catalog}'")
        return schemas
    except Exception as exc:
        logger.error(f"Failed to list schemas for catalog '{catalog}': {exc}", exc_info=True)
        raise


def list_tables(catalog: str, schema: str) -> list[dict[str, Any]]:
    """
    List all tables in a specific catalog and schema.

    Args:
        catalog: Catalog name
        schema: Schema name

    Returns:
        List of table information dictionaries

    Raises:
        Exception: If table listing fails
    """
    table_ref = f"{catalog}.{schema}"
    logger.info(f"Listing tables for: {table_ref}")
    try:
        tables = trino_client.get_tables(catalog, schema)
        logger.info(f"Tables listed successfully: {len(tables)} found for '{table_ref}'")
        return tables
    except Exception as exc:
        logger.error(f"Failed to list tables for '{table_ref}': {exc}", exc_info=True)
        raise


def get_table_info(catalog: str, schema: str, table: str) -> dict[str, Any]:
    """
    Get detailed information about a specific table.

    Args:
        catalog: Catalog name
        schema: Schema name
        table: Table name

    Returns:
        Dictionary with table information including columns

    Raises:
        Exception: If table info retrieval fails
    """
    table_ref = f"{catalog}.{schema}.{table}"
    logger.info(f"Fetching table info: {table_ref}")
    try:
        table_info = trino_client.get_table_info(catalog, schema, table)
        column_count = len(table_info.get("columns", []))
        logger.info(f"Table info fetched successfully: {column_count} columns for '{table_ref}'")
        return table_info
    except Exception as exc:
        logger.error(f"Failed to fetch table info for '{table_ref}': {exc}", exc_info=True)
        raise
