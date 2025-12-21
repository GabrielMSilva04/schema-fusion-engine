"""Star schema support for SchemaFusion Engine.

This module implements star schema modeling (facts and dimensions) as required
by EasyBDI 2.0 architecture. Star schemas enable OLAP-style queries over fusion views.
"""

import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from src.core.infrastructure.config import settings
from src.core.infrastructure.models import StarSchema, get_session
from src.core.query.trino_client import trino_client
from src.exceptions.fusion import StarSchemaError

logger = logging.getLogger(__name__)

# Constants
COLUMN_SEPARATOR = ",\n        "


def _validate_view_exists(view_name: str) -> tuple[bool, str]:
    """
    Validate that a view exists in Trino.

    Args:
        view_name: View name (can be fully qualified catalog.schema.view or just view)

    Returns:
        Tuple of (exists: bool, error_message: str)
    """
    try:
        # Parse view name (could be catalog.schema.view or just view)
        parts = view_name.split(".")
        if len(parts) == 3:
            catalog, schema, table = parts
        elif len(parts) == 1:
            catalog = settings.view_catalog
            schema = settings.view_schema
            table = parts[0]
        else:
            return False, f"Invalid view name format: {view_name}"

        # Check if view exists
        tables = trino_client.get_tables(catalog, schema)
        table_names = [t["name"] for t in tables]
        if table not in table_names:
            return False, f"View '{catalog}.{schema}.{table}' does not exist"

        return True, ""
    except Exception as exc:
        logger.error(f"Failed to validate view {view_name}: {exc}")
        return False, f"Failed to validate view: {str(exc)}"


def _create_dimension_view(
    dimension_name: str,
    source_view: str,
    key_column: str,
    attributes: list[dict[str, Any]],
) -> str:
    """
    Create a dimension view in Trino.

    Args:
        dimension_name: Name for the dimension view
        source_view: Source fusion view name
        key_column: Primary key column name
        attributes: List of dimension attributes

    Returns:
        SQL CREATE VIEW statement
    """
    view_catalog = settings.view_catalog
    view_schema = settings.view_schema

    # Build SELECT clause with key column and attributes
    select_columns = [f"{key_column} AS {key_column}"]
    for attr in attributes:
        attr_name = attr["name"]
        source_col = attr["source_column"]
        select_columns.append(f"{source_col} AS {attr_name}")

    select_clause = COLUMN_SEPARATOR.join(select_columns)

    # Parse source view (could be catalog.schema.view or just view)
    source_parts = source_view.split(".")
    if len(source_parts) == 3:
        source_ref = source_view
    elif len(source_parts) == 1:
        source_ref = f"{settings.view_catalog}.{settings.view_schema}.{source_view}"
    else:
        source_ref = source_view

    sql = f"""
CREATE OR REPLACE VIEW {view_catalog}.{view_schema}.{dimension_name} AS
SELECT
        {select_clause}
FROM {source_ref}
"""

    return sql.strip()


def _create_fact_view(
    fact_view_name: str,
    source_view: str,
    measures: list[dict[str, Any]],
    dimension_keys: list[str],
    dimensions: list[dict[str, Any]],
    star_schema_name: str,
) -> str:
    """
    Create a fact view with JOINs to dimension views.

    Args:
        fact_view_name: Name for the fact view
        source_view: Source fusion view name
        measures: List of measure definitions
        dimension_keys: List of foreign key column names
        dimensions: List of dimension definitions
        star_schema_name: Parent star schema name used to namespace dimension views

    Returns:
        SQL CREATE VIEW statement
    """
    view_catalog = settings.view_catalog
    view_schema = settings.view_schema

    # Parse source view
    source_parts = source_view.split(".")
    if len(source_parts) == 3:
        source_ref = source_view
    elif len(source_parts) == 1:
        source_ref = f"{settings.view_catalog}.{settings.view_schema}.{source_view}"
    else:
        source_ref = source_view

    # Build SELECT clause with measures (raw columns, aggregation happens in OLAP query)
    select_columns = []
    for measure in measures:
        source_col = measure["source_column"]
        measure_name = measure["name"]
        select_columns.append(f"f.{source_col} AS {measure_name}")

    # Add dimension foreign keys
    for dim_key in dimension_keys:
        select_columns.append(f"f.{dim_key} AS {dim_key}")

    select_clause = COLUMN_SEPARATOR.join(select_columns)

    # Build JOINs to dimension views
    joins = []
    for i, dimension in enumerate(dimensions):
        dim_name = dimension["name"]
        dim_key = dimension["key_column"]
        # Find matching foreign key in dimension_keys
        fk_col = None
        for fk in dimension_keys:
            # Try to match by name (e.g., customer_id -> customer_dim)
            if dim_key.lower() in fk.lower() or fk.lower() in dim_key.lower():
                fk_col = fk
                break
        if not fk_col:
            # Default to first dimension_key if no match
            fk_col = dimension_keys[i] if i < len(dimension_keys) else dimension_keys[0]

        dim_view_name = f"{star_schema_name}_{dim_name}"
        dim_view_ref = f"{view_catalog}.{view_schema}.{dim_view_name}"
        joins.append(f"LEFT JOIN {dim_view_ref} d{i} ON f.{fk_col} = d{i}.{dim_key}")

    join_clause = "\n        ".join(joins) if joins else ""

    sql = f"""
CREATE OR REPLACE VIEW {view_catalog}.{view_schema}.{fact_view_name} AS
SELECT
        {select_clause}
FROM {source_ref} f
        {join_clause}
"""

    return sql.strip()


def create_star_schema(star_schema_def: dict[str, Any]) -> dict[str, Any]:
    """
    Create a star schema with fact table and dimensions.

    This creates dimension views and a fact view that can be queried using
    OLAP-style queries.

    Args:
        star_schema_def: Star schema definition containing:
            - name: Star schema name
            - fact_table: Fact table definition
            - dimensions: List of dimension definitions

    Returns:
        Dictionary with status, message, and generated SQL
    """
    schema_name = star_schema_def.get("name")
    fact_table = star_schema_def.get("fact_table", {})
    dimensions = star_schema_def.get("dimensions", [])

    logger.info(f"Creating star schema: {schema_name}")

    try:
        # Validate inputs
        if not schema_name:
            return {
                "status": "error",
                "message": "Star schema name is required",
                "star_schema_name": None,
                "sql": None,
            }

        fact_source_view = fact_table.get("source_view")
        if not fact_source_view:
            return {
                "status": "error",
                "message": "Fact table source_view is required",
                "star_schema_name": schema_name,
                "sql": None,
            }

        # Validate that source views exist
        exists, error_msg = _validate_view_exists(fact_source_view)
        if not exists:
            return {
                "status": "error",
                "message": f"Fact source view validation failed: {error_msg}",
                "star_schema_name": schema_name,
                "sql": None,
            }

        for dimension in dimensions:
            dim_source_view = dimension.get("source_view")
            if not dim_source_view:
                return {
                    "status": "error",
                    "message": f"Dimension '{dimension.get('name')}' source_view is required",
                    "star_schema_name": schema_name,
                    "sql": None,
                }
            exists, error_msg = _validate_view_exists(dim_source_view)
            if not exists:
                return {
                    "status": "error",
                    "message": f"Dimension source view validation failed: {error_msg}",
                    "star_schema_name": schema_name,
                    "sql": None,
                }

        # Create dimension views
        dimension_view_names = []
        dimension_sqls = []
        for dimension in dimensions:
            dim_name = f"{schema_name}_{dimension['name']}"
            dim_sql = _create_dimension_view(
                dimension_name=dim_name,
                source_view=dimension["source_view"],
                key_column=dimension["key_column"],
                attributes=dimension.get("attributes", []),
            )
            dimension_view_names.append(dim_name)
            dimension_sqls.append(dim_sql)

            # Execute CREATE VIEW for dimension
            trino_client.execute_query(dim_sql)
            logger.info(f"Created dimension view: {dim_name}")

        # Create fact view
        fact_view_name = f"{schema_name}_{fact_table['name']}"
        fact_sql = _create_fact_view(
            fact_view_name=fact_view_name,
            source_view=fact_source_view,
            measures=fact_table.get("measures", []),
            dimension_keys=fact_table.get("dimension_keys", []),
            dimensions=dimensions,
            star_schema_name=schema_name,
        )

        # Execute CREATE VIEW for fact table
        trino_client.execute_query(fact_sql)
        logger.info(f"Created fact view: {fact_view_name}")

        # Store star schema metadata in database
        session: Session = get_session()
        try:
            # Check if star schema already exists
            existing = session.query(StarSchema).filter_by(name=schema_name).first()
            if existing:
                # Update existing
                existing.fact_table_def = fact_table  # type: ignore[assignment]
                existing.dimensions_def = dimensions  # type: ignore[assignment]
                existing.fact_view_name = fact_view_name  # type: ignore[assignment]
                existing.dimension_view_names = dimension_view_names  # type: ignore[assignment]
                existing.updated_at = datetime.now(UTC)  # type: ignore[assignment]
            else:
                # Create new
                star_schema = StarSchema(
                    name=schema_name,
                    description=star_schema_def.get("description"),
                    fact_table_def=fact_table,
                    dimensions_def=dimensions,
                    fact_view_name=fact_view_name,
                    dimension_view_names=dimension_view_names,
                )
                session.add(star_schema)
            session.commit()
        except Exception as db_exc:
            session.rollback()
            logger.error(f"Failed to store star schema metadata: {db_exc}")
            # Continue anyway - views are created
        finally:
            session.close()

        # Combine all SQL statements
        all_sql = "\n\n".join(dimension_sqls + [fact_sql])

        return {
            "status": "success",
            "message": f"Star schema '{schema_name}' created successfully",
            "star_schema_name": schema_name,
            "sql": all_sql,
        }

    except Exception as exc:
        logger.error(f"Failed to create star schema: {exc}", exc_info=True)
        error_msg = f"Failed to create star schema: {str(exc)}"
        raise StarSchemaError(
            error_msg,
            details={"star_schema_name": schema_name},
        ) from exc


def generate_star_schema_query(
    star_schema_name: str,
    measures: list[str],
    dimensions: list[str] = None,
    filters: dict[str, Any] = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """
    Generate an OLAP-style query for a star schema.

    Args:
        star_schema_name: Name of the star schema
        measures: List of measures to aggregate (e.g., ['total_sales', 'order_count'])
        dimensions: List of dimension attributes to group by (e.g., ['customer_name', 'product_category'])
        filters: Dictionary of filters on dimension attributes
        limit: Maximum number of rows to return

    Returns:
        Dictionary with SQL query and metadata
    """
    if dimensions is None:
        dimensions = []
    if filters is None:
        filters = {}

    # Load star schema from database
    session: Session = get_session()
    try:
        star_schema = session.query(StarSchema).filter_by(name=star_schema_name).first()
        if not star_schema:
            return {
                "status": "error",
                "message": f"Star schema '{star_schema_name}' not found",
                "sql": None,
            }

        fact_table_def = star_schema.fact_table_def
        dimensions_def = star_schema.dimensions_def
        fact_view_name = star_schema.fact_view_name
        dimension_view_names = star_schema.dimension_view_names
    finally:
        session.close()

    view_catalog = settings.view_catalog
    view_schema = settings.view_schema
    fact_view_ref = f"{view_catalog}.{view_schema}.{fact_view_name}"

    # Build SELECT clause with aggregated measures
    select_parts = []
    for measure_name in measures:
        # Find measure definition
        measure_def = None
        for m in fact_table_def.get("measures", []):
            if m["name"] == measure_name:
                measure_def = m
                break

        if measure_def:
            aggregation = measure_def.get("aggregation", "SUM").upper()
            select_parts.append(f"{aggregation}({measure_name}) AS {measure_name}")
        else:
            # Default to SUM if measure not found
            select_parts.append(f"SUM({measure_name}) AS {measure_name}")

    # Add dimension attributes to SELECT and GROUP BY
    group_by_parts = []
    for dim_attr in dimensions:
        # Find which dimension this attribute belongs to
        found = False
        for i, dim_def in enumerate(dimensions_def):
            for attr in dim_def.get("attributes", []):
                if attr["name"] == dim_attr:
                    dim_view_name = dimension_view_names[i]
                    dim_view_ref = f"{view_catalog}.{view_schema}.{dim_view_name}"
                    select_parts.append(f"d{i}.{dim_attr} AS {dim_attr}")
                    group_by_parts.append(f"d{i}.{dim_attr}")
                    found = True
                    break
            if found:
                break

        if not found:
            # Try to use directly from fact view
            select_parts.append(f"f.{dim_attr} AS {dim_attr}")
            group_by_parts.append(f"f.{dim_attr}")

    select_clause = COLUMN_SEPARATOR.join(select_parts)

    # Build JOINs to dimension views
    joins = []
    for i, dimension in enumerate(dimensions_def):
        dim_view_name = dimension_view_names[i]
        dim_view_ref = f"{view_catalog}.{view_schema}.{dim_view_name}"
        dim_key = dimension["key_column"]
        # Find matching foreign key
        fk_col = None
        for fk in fact_table_def.get("dimension_keys", []):
            if dim_key.lower() in fk.lower() or fk.lower() in dim_key.lower():
                fk_col = fk
                break
        if not fk_col and fact_table_def.get("dimension_keys"):
            fk_col = (
                fact_table_def["dimension_keys"][i]
                if i < len(fact_table_def["dimension_keys"])
                else fact_table_def["dimension_keys"][0]
            )

        if fk_col:
            joins.append(f"LEFT JOIN {dim_view_ref} d{i} ON f.{fk_col} = d{i}.{dim_key}")

    join_clause = "\n        ".join(joins) if joins else ""

    # Build WHERE clause for filters
    where_parts = []
    for filter_key, filter_value in filters.items():
        # Find which dimension this filter belongs to
        found = False
        for i, dim_def in enumerate(dimensions_def):
            for attr in dim_def.get("attributes", []):
                if attr["name"] == filter_key:
                    where_parts.append(f"d{i}.{filter_key} = '{filter_value}'")
                    found = True
                    break
            if found:
                break

        if not found:
            # Try fact view directly
            where_parts.append(f"f.{filter_key} = '{filter_value}'")

    where_clause = "\n        WHERE " + " AND ".join(where_parts) if where_parts else ""

    # Build GROUP BY clause
    group_by_clause = "\n        GROUP BY " + ", ".join(group_by_parts) if group_by_parts else ""

    # Build LIMIT clause
    limit_clause = f"\n        LIMIT {limit}" if limit else ""

    sql = f"""
SELECT
        {select_clause}
FROM {fact_view_ref} f
        {join_clause}{where_clause}{group_by_clause}{limit_clause}
"""

    return {
        "status": "success",
        "message": "Query generated successfully",
        "sql": sql.strip(),
        "star_schema_name": star_schema_name,
    }


def list_star_schemas() -> list[dict[str, Any]]:
    """
    List all created star schemas.

    Returns:
        List of star schema metadata dictionaries
    """
    session: Session = get_session()
    try:
        schemas = session.query(StarSchema).all()
        return [
            {
                "name": schema.name,
                "fact_table": schema.fact_table_def.get("name"),
                "dimension_count": len(schema.dimensions_def),
                "created_at": schema.created_at.isoformat() if schema.created_at else None,
            }
            for schema in schemas
        ]
    finally:
        session.close()


def get_star_schema(name: str) -> dict[str, Any] | None:
    """
    Get star schema definition by name.

    Args:
        name: Star schema name

    Returns:
        Star schema definition or None if not found
    """
    session: Session = get_session()
    try:
        schema = session.query(StarSchema).filter_by(name=name).first()
        if not schema:
            return None

        return {
            "name": schema.name,
            "description": schema.description,
            "fact_table": schema.fact_table_def,
            "dimensions": schema.dimensions_def,
            "fact_view_name": schema.fact_view_name,
            "dimension_view_names": schema.dimension_view_names,
            "created_at": schema.created_at.isoformat() if schema.created_at else None,
            "updated_at": schema.updated_at.isoformat() if schema.updated_at else None,
        }
    finally:
        session.close()


def delete_star_schema(name: str) -> dict[str, Any]:
    """
    Delete a star schema.

    Args:
        name: Star schema name

    Returns:
        Dictionary with status and message
    """
    session: Session = get_session()
    try:
        schema = session.query(StarSchema).filter_by(name=name).first()
        if not schema:
            return {
                "status": "error",
                "message": f"Star schema '{name}' not found",
            }

        view_catalog = settings.view_catalog
        view_schema = settings.view_schema

        # Drop fact view
        fact_view_ref = f"{view_catalog}.{view_schema}.{schema.fact_view_name}"
        try:
            drop_fact_sql = f"DROP VIEW IF EXISTS {fact_view_ref}"
            trino_client.execute_query(drop_fact_sql)
            logger.info(f"Dropped fact view: {fact_view_ref}")
        except Exception as exc:
            logger.warning(f"Failed to drop fact view {fact_view_ref}: {exc}")

        # Drop dimension views
        # Type check: dimension_view_names is a list when accessed from instance
        dimension_view_names: list[str] = schema.dimension_view_names  # type: ignore[assignment]
        for dim_view_name in dimension_view_names:
            dim_view_ref = f"{view_catalog}.{view_schema}.{dim_view_name}"
            try:
                drop_dim_sql = f"DROP VIEW IF EXISTS {dim_view_ref}"
                trino_client.execute_query(drop_dim_sql)
                logger.info(f"Dropped dimension view: {dim_view_ref}")
            except Exception as exc:
                logger.warning(f"Failed to drop dimension view {dim_view_ref}: {exc}")

        # Delete from database
        session.delete(schema)
        session.commit()

        return {
            "status": "success",
            "message": f"Star schema '{name}' deleted successfully",
        }
    except Exception as exc:
        session.rollback()
        logger.error(f"Failed to delete star schema: {exc}", exc_info=True)
        return {
            "status": "error",
            "message": f"Failed to delete star schema: {str(exc)}",
        }
    finally:
        session.close()
