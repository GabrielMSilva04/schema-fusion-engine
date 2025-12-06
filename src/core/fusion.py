"""Fusion Engine - Generate Trino views for federated queries."""

import logging
from typing import Any

from src.core.config import settings
from src.core.trino_client import trino_client

logger = logging.getLogger(__name__)


def generate_view_sql(
    view_name: str,
    mappings: list[dict[str, Any]],
    source_a: dict[str, str],
    source_b: dict[str, str],
    join_condition: str | None = None,
) -> str:
    """
    Construct CREATE VIEW statement for federated data.

    This generates a Trino view that combines data from multiple sources
    using JOIN (vertical partitioning) or UNION ALL (horizontal partitioning).

    Args:
        view_name: Name for the view (e.g., 'global_customers')
        mappings: List of column mappings
                   Example: [{'global': 'email', 'source_a': 'email', 'source_b': 'email_addr'}]
        source_a: Source A definition {'catalog': 'postgres', 'schema': 'public', 'table': 'users'}
        source_b: Source B definition {'catalog': 'mongo', 'schema': 'testdb', 'table': 'customers'}
        join_condition: Optional JOIN condition (e.g., 'p.id = m._id')
                       If None, assumes UNION ALL (horizontal partitioning)

    Returns:
        SQL DDL statement for CREATE VIEW
    """
    # Build SELECT clause with column aliases
    select_parts = []
    for mapping in mappings:
        global_name = mapping.get("global")
        source_a_col = mapping.get("source_a")
        source_b_col = mapping.get("source_b")

        if join_condition:
            # Vertical partitioning (JOIN)
            # Prefer source_a, fallback to source_b with COALESCE
            if source_a_col and source_b_col:
                select_parts.append(
                    f"COALESCE(p.{source_a_col}, m.{source_b_col}) AS {global_name}",
                )
            elif source_a_col:
                select_parts.append(f"p.{source_a_col} AS {global_name}")
            elif source_b_col:
                select_parts.append(f"m.{source_b_col} AS {global_name}")
        else:
            # Horizontal partitioning (UNION ALL)
            # Need to handle type casting - TODO: implement type coercion
            if source_a_col:
                select_parts.append(f"a.{source_a_col} AS {global_name}")
            elif source_b_col:
                select_parts.append(f"b.{source_b_col} AS {global_name}")

    select_clause = ",\n        ".join(select_parts)

    # Build FROM clause
    source_a_ref = f"{source_a['catalog']}.{source_a['schema']}.{source_a['table']}"
    source_b_ref = f"{source_b['catalog']}.{source_b['schema']}.{source_b['table']}"

    if join_condition:
        # Vertical partitioning: JOIN
        from_clause = f"""
        FROM {source_a_ref} p
        JOIN {source_b_ref} m ON {join_condition}
        """
    else:
        # Horizontal partitioning: UNION ALL
        from_clause = f"""
        FROM (
            SELECT {select_clause}
            FROM {source_a_ref} a
            UNION ALL
            SELECT {select_clause}
            FROM {source_b_ref} b
        )
        """

    # Construct full SQL
    # Use memory catalog for views (supports CREATE VIEW)
    # Can be configured via settings.view_catalog and settings.view_schema
    view_catalog = settings.view_catalog
    view_schema = settings.view_schema
    sql = f"""
    CREATE OR REPLACE VIEW {view_catalog}.{view_schema}.{view_name} AS
    SELECT
        {select_clause}
    {from_clause}
    """

    return sql.strip()


def apply_fusion(view_sql: str) -> dict[str, Any]:
    """
    Execute the CREATE VIEW statement on Trino.

    Args:
        view_sql: SQL DDL statement for CREATE VIEW

    Returns:
        Dictionary with execution result
    """
    try:
        # Execute DDL statement
        trino_client.execute_query(view_sql)
        logger.info(
            f"View created successfully: {view_sql.split('VIEW')[1].split('AS')[0].strip()}"
        )
        # Extract view name from SQL for better logging
        view_name = view_sql.split("VIEW")[1].split("AS")[0].strip()
        return {
            "status": "success",
            "message": "View created successfully",
            "view_name": view_name,
            "sql": view_sql,
        }
    except Exception as exc:
        logger.error(f"Failed to create view: {exc}")
        return {
            "status": "error",
            "message": str(exc),
            "sql": view_sql,
        }


def generate_fusion_from_matches(
    view_name: str,
    matches: list[dict[str, Any]],
    source_a: dict[str, str],
    source_b: dict[str, str],
    join_key_a: str = "id",
    join_key_b: str = "_id",
) -> dict[str, Any]:
    """
    Generate and apply fusion view from schema matching results.

    Args:
        view_name: Name for the generated view
        matches: List of column matches from matching engine
        source_a: Source A definition
        source_b: Source B definition
        join_key_a: Column name in source A for joining
        join_key_b: Column name in source B for joining

    Returns:
        Dictionary with fusion result
    """
    # Convert matches to mappings format
    mappings = []
    for match in matches:
        mappings.append(
            {
                "global": match.get("source_col"),  # Use source as global name
                "source_a": match.get("source_col"),
                "source_b": match.get("target_col"),
            },
        )

    # Generate join condition with type casting for compatibility
    # MongoDB ObjectId needs to be cast to VARCHAR for comparison with other types
    join_key_a_expr = f"p.{join_key_a}"
    join_key_b_expr = f"m.{join_key_b}"

    # If MongoDB is involved, cast ObjectId to VARCHAR
    # Also cast the other side to VARCHAR for compatibility
    if source_b.get("catalog") == "mongo" and join_key_b == "_id":
        # MongoDB _id is ObjectId, cast both to VARCHAR
        join_key_a_expr = f"CAST(p.{join_key_a} AS VARCHAR)"
        join_key_b_expr = f"CAST(m.{join_key_b} AS VARCHAR)"
    elif source_a.get("catalog") == "mongo" and join_key_a == "_id":
        # MongoDB _id is ObjectId, cast both to VARCHAR
        join_key_a_expr = f"CAST(p.{join_key_a} AS VARCHAR)"
        join_key_b_expr = f"CAST(m.{join_key_b} AS VARCHAR)"

    join_condition = f"{join_key_a_expr} = {join_key_b_expr}"

    # Generate SQL
    view_sql = generate_view_sql(
        view_name=view_name,
        mappings=mappings,
        source_a=source_a,
        source_b=source_b,
        join_condition=join_condition,
    )

    # Apply fusion
    result = apply_fusion(view_sql)
    return result


# TODO: Add support for type coercion/casting in UNION ALL scenarios
# TODO: Add support for multiple sources (more than 2)
# TODO: Add view management (list, drop, update views)
# TODO: Add support for Hive catalog or Memory catalog for views
# TODO: Add validation of view SQL before execution
# TODO: Add support for horizontal partitioning (UNION ALL)
