"""Persistence layer for fusion views (global schema management).

This module provides functions to persist, retrieve, and manage fusion view metadata,
enabling persistent global schema management as per EasyBDI architecture.
"""

import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from src.core.infrastructure.models import FusionView, get_session

logger = logging.getLogger(__name__)


def persist_fusion_view(
    view_name: str,
    fusion_type: str,
    sources: list[dict[str, Any]],
    matches: list[dict[str, Any]],
    view_sql: str,
    view_catalog: str,
    view_schema: str,
    join_keys: list[dict[str, str]] | None = None,
    enable_type_coercion: bool = True,
    description: str | None = None,
) -> dict[str, Any]:
    """
    Persist fusion view metadata to database.

    Args:
        view_name: Name of the fusion view
        fusion_type: "join" or "union"
        sources: List of source definitions
        matches: Column mappings/matches
        view_sql: Generated SQL for the view
        view_catalog: Catalog where view is created
        view_schema: Schema where view is created
        join_keys: Join keys (for JOIN fusion type)
        enable_type_coercion: Whether type coercion is enabled
        description: Optional description

    Returns:
        Dictionary with persistence result
    """
    session: Session = get_session()
    try:
        # Check if fusion view already exists
        existing = session.query(FusionView).filter_by(view_name=view_name).first()
        if existing:
            # Update existing
            existing.fusion_type = fusion_type  # type: ignore[assignment]
            existing.source_count = len(sources)  # type: ignore[assignment]
            existing.sources = sources  # type: ignore[assignment]
            existing.matches = matches  # type: ignore[assignment]
            existing.join_keys = join_keys  # type: ignore[assignment]
            existing.view_sql = view_sql  # type: ignore[assignment]
            existing.view_catalog = view_catalog  # type: ignore[assignment]
            existing.view_schema = view_schema  # type: ignore[assignment]
            existing.enable_type_coercion = "true" if enable_type_coercion else "false"  # type: ignore[assignment]
            if description:
                existing.description = description  # type: ignore[assignment]
            existing.updated_at = datetime.now(UTC)  # type: ignore[assignment]
            logger.info(f"Updated fusion view metadata: {view_name}")
        else:
            # Create new
            fusion_view = FusionView(
                view_name=view_name,
                description=description,
                fusion_type=fusion_type,
                source_count=len(sources),
                sources=sources,
                matches=matches,
                join_keys=join_keys,
                view_sql=view_sql,
                view_catalog=view_catalog,
                view_schema=view_schema,
                enable_type_coercion="true" if enable_type_coercion else "false",
            )
            session.add(fusion_view)
            logger.info(f"Persisted fusion view metadata: {view_name}")
        session.commit()
        return {"status": "success", "message": f"Fusion view '{view_name}' persisted"}
    except Exception as exc:
        session.rollback()
        logger.error(f"Failed to persist fusion view metadata: {exc}", exc_info=True)
        return {"status": "error", "message": f"Failed to persist: {str(exc)}"}
    finally:
        session.close()


def list_fusion_views() -> list[dict[str, Any]]:
    """
    List all persisted fusion views.

    Returns:
        List of fusion view definitions
    """
    session: Session = get_session()
    try:
        views = session.query(FusionView).order_by(FusionView.created_at.desc()).all()
        return [
            {
                "view_name": view.view_name,
                "description": view.description,
                "fusion_type": view.fusion_type,
                "source_count": view.source_count,
                "sources": view.sources,
                "matches": view.matches,
                "join_keys": view.join_keys,
                "view_sql": view.view_sql,
                "view_catalog": view.view_catalog,
                "view_schema": view.view_schema,
                "enable_type_coercion": view.enable_type_coercion == "true",
                "created_at": view.created_at.isoformat() if view.created_at else None,
                "updated_at": view.updated_at.isoformat() if view.updated_at else None,
            }
            for view in views
        ]
    finally:
        session.close()


def get_fusion_view(view_name: str) -> dict[str, Any] | None:
    """
    Get fusion view definition by name.

    Args:
        view_name: Fusion view name

    Returns:
        Fusion view definition or None if not found
    """
    session: Session = get_session()
    try:
        view = session.query(FusionView).filter_by(view_name=view_name).first()
        if not view:
            return None

        return {
            "view_name": view.view_name,
            "description": view.description,
            "fusion_type": view.fusion_type,
            "source_count": view.source_count,
            "sources": view.sources,
            "matches": view.matches,
            "join_keys": view.join_keys,
            "view_sql": view.view_sql,
            "view_catalog": view.view_catalog,
            "view_schema": view.view_schema,
            "enable_type_coercion": view.enable_type_coercion == "true",
            "created_at": view.created_at.isoformat() if view.created_at else None,
            "updated_at": view.updated_at.isoformat() if view.updated_at else None,
        }
    finally:
        session.close()


def delete_fusion_view(view_name: str) -> dict[str, Any]:
    """
    Delete fusion view metadata from database.

    Note: This only removes the metadata. The actual Trino view must be
    dropped separately using DROP VIEW statement.

    Args:
        view_name: Fusion view name

    Returns:
        Dictionary with deletion result
    """
    session: Session = get_session()
    try:
        view = session.query(FusionView).filter_by(view_name=view_name).first()
        if not view:
            return {"status": "error", "message": f"Fusion view '{view_name}' not found"}

        session.delete(view)
        session.commit()
        logger.info(f"Deleted fusion view metadata: {view_name}")
        return {"status": "success", "message": f"Fusion view '{view_name}' deleted"}
    except Exception as exc:
        session.rollback()
        logger.error(f"Failed to delete fusion view: {exc}", exc_info=True)
        return {"status": "error", "message": f"Failed to delete: {str(exc)}"}
    finally:
        session.close()
