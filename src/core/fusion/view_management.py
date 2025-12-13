"""View management functions for Trino views.

This module provides functions for managing Trino views (listing, dropping)
that can be used by both API and CLI layers.
"""

import logging
from typing import Any

from src.core.infrastructure.config import settings
from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)


def drop_trino_view(
    view_name: str,
    catalog: str | None = None,
    schema: str | None = None,
) -> dict[str, Any]:
    """
    Drop a Trino view.

    Args:
        view_name: Name of the view to drop
        catalog: Catalog name (defaults to settings.view_catalog)
        schema: Schema name (defaults to settings.view_schema)

    Returns:
        Dictionary with operation result

    Raises:
        Exception: If view drop fails
    """
    catalog = catalog or settings.view_catalog
    schema = schema or settings.view_schema
    view_ref = f"{catalog}.{schema}.{view_name}"

    logger.info(f"Dropping view: {view_ref}")

    try:
        drop_sql = f"DROP VIEW IF EXISTS {view_ref}"
        trino_client.execute_query(drop_sql)

        logger.info(f"View dropped successfully: {view_ref}")

        return {
            "status": "success",
            "message": f"View {view_ref} dropped successfully",
            "view_name": view_name,
        }
    except Exception as exc:
        logger.error(f"Failed to drop view {view_ref}: {exc}", exc_info=True)
        raise
