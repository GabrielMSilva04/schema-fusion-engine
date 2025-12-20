"""Fusion Engine - Generate Trino views for federated queries."""

import logging
from typing import Any

from src.core.infrastructure.config import settings
from src.core.query.query_validation import validate_sql
from src.core.query.trino_client import trino_client
from src.utils.type_converters import (
    TYPE_COERCION_MAP,
    get_common_type,
    normalize_trino_type,
)

logger = logging.getLogger(__name__)


def get_column_type_map(
    catalog: str,
    schema: str,
    table: str,
) -> dict[str, str]:
    """
    Get a mapping of column names to their types for a table.

    Args:
        catalog: Catalog name
        schema: Schema name
        table: Table name

    Returns:
        Dictionary mapping column names to types
    """
    try:
        table_info = trino_client.get_table_info(catalog, schema, table)
        return {col["name"]: col["type"] for col in table_info.get("columns", [])}
    except Exception as exc:
        logger.warning(
            f"Failed to fetch column types for {catalog}.{schema}.{table}: {exc}",
        )
        return {}


def generate_view_sql(
    view_name: str,
    mappings: list[dict[str, Any]],
    source_a: dict[str, str],
    source_b: dict[str, str],
    join_condition: str | None = None,
    enable_type_coercion: bool = True,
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
        enable_type_coercion: Whether to enable type coercion for UNION ALL (default: True)

    Returns:
        SQL DDL statement for CREATE VIEW
    """
    # Get column type maps for type coercion in UNION ALL
    type_map_a: dict[str, str] = {}
    type_map_b: dict[str, str] = {}

    if not join_condition and enable_type_coercion:
        type_map_a = get_column_type_map(
            source_a["catalog"],
            source_a["schema"],
            source_a["table"],
        )
        type_map_b = get_column_type_map(
            source_b["catalog"],
            source_b["schema"],
            source_b["table"],
        )

    # Build SELECT clause with column aliases
    select_parts_a: list[str] = []
    select_parts_b: list[str] = []

    for mapping in mappings:
        global_name = mapping.get("global")
        source_a_col = mapping.get("source_a")
        source_b_col = mapping.get("source_b")

        if join_condition:
            # Vertical partitioning (JOIN)
            # Prefer source_a, fallback to source_b with COALESCE
            # Handle nested MongoDB fields (e.g., profile.fullName)
            def quote_column(col: str, alias: str) -> str:
                """Quote column identifier, handling nested fields."""
                if "." in col and not col.startswith('"'):
                    # Nested field like profile.fullName - quote each level
                    parts = col.split(".")
                    quoted_parts = [f'"{part}"' for part in parts]
                    return f"{alias}.{'.'.join(quoted_parts)}"
                return f'{alias}."{col}"'

            if source_a_col and source_b_col:
                col_a = quote_column(source_a_col, "p")
                col_b = quote_column(source_b_col, "m")
                select_parts_a.append(
                    f'COALESCE({col_a}, {col_b}) AS "{global_name}"',
                )
            elif source_a_col:
                col_a = quote_column(source_a_col, "p")
                select_parts_a.append(f'{col_a} AS "{global_name}"')
            elif source_b_col:
                col_b = quote_column(source_b_col, "m")
                select_parts_a.append(f'{col_b} AS "{global_name}"')
        else:
            # Horizontal partitioning (UNION ALL)
            # Handle type coercion and missing columns
            # Both sides must have the same columns in the same order
            col_a_expr = None
            col_b_expr = None
            common_type = "VARCHAR"  # Default type

            # Determine expressions for both sides
            if source_a_col and source_b_col:
                # Column exists in both sources
                if (
                    enable_type_coercion
                    and source_a_col in type_map_a
                    and source_b_col in type_map_b
                ):
                    type_a = type_map_a[source_a_col]
                    type_b = type_map_b[source_b_col]
                    common_type = get_common_type(type_a, type_b, TYPE_COERCION_MAP)
                    col_a_expr = f"CAST(a.{source_a_col} AS {common_type})"
                    col_b_expr = f"CAST(b.{source_b_col} AS {common_type})"
                else:
                    # No type coercion or types not available
                    col_a_expr = f"a.{source_a_col}"
                    col_b_expr = f"b.{source_b_col}"
            elif source_a_col:
                # Column only in source_a
                if enable_type_coercion and source_a_col in type_map_a:
                    type_a = type_map_a[source_a_col]
                    common_type = TYPE_COERCION_MAP.get(
                        normalize_trino_type(type_a),
                        "VARCHAR",
                    )
                    col_a_expr = f"CAST(a.{source_a_col} AS {common_type})"
                else:
                    col_a_expr = f"a.{source_a_col}"
                    common_type = "VARCHAR"
                col_b_expr = f"CAST(NULL AS {common_type})"
            elif source_b_col:
                # Column only in source_b
                if enable_type_coercion and source_b_col in type_map_b:
                    type_b = type_map_b[source_b_col]
                    common_type = TYPE_COERCION_MAP.get(
                        normalize_trino_type(type_b),
                        "VARCHAR",
                    )
                    col_b_expr = f"CAST(b.{source_b_col} AS {common_type})"
                else:
                    col_b_expr = f"b.{source_b_col}"
                    common_type = "VARCHAR"
                col_a_expr = f"CAST(NULL AS {common_type})"

            # Build expressions for both sides of UNION ALL (always add both)
            if col_a_expr and col_b_expr:
                select_parts_a.append(f"{col_a_expr} AS {global_name}")
                select_parts_b.append(f"{col_b_expr} AS {global_name}")

    if join_condition:
        select_clause = ",\n        ".join(select_parts_a)
    else:
        # For UNION ALL, both sides should have the same columns in the same order
        # They are built together in the loop above, so they should match
        select_clause = ",\n        ".join(select_parts_a)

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
        # Build separate SELECT clauses for each side (they should match)
        select_clause_b = ",\n        ".join(select_parts_b)
        from_clause = f"""
        FROM (
            SELECT {select_clause}
            FROM {source_a_ref} a
            UNION ALL
            SELECT {select_clause_b}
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


def apply_fusion(view_sql: str, validate: bool = True) -> dict[str, Any]:
    """
    Execute the CREATE VIEW statement on Trino.

    Args:
        view_sql: SQL DDL statement for CREATE VIEW
        validate: Whether to validate SQL before execution (default: True)

    Returns:
        Dictionary with execution result
    """
    # Validate SQL before execution
    if validate:
        is_valid, error_msg = validate_sql(view_sql)
        if not is_valid:
            logger.error(f"SQL validation failed: {error_msg}")
            return {
                "status": "error",
                "message": f"SQL validation failed: {error_msg}",
                "sql": view_sql,
            }

    # Extract view name from SQL for better logging
    try:
        view_name = view_sql.split("VIEW")[1].split("AS")[0].strip()
    except (IndexError, AttributeError):
        view_name = "unknown"

    try:
        # Execute DDL statement
        trino_client.execute_query(view_sql)
        logger.info(f"View created successfully: {view_name}")
        return {
            "status": "success",
            "message": "View created successfully",
            "view_name": view_name,
            "sql": view_sql,
        }
    except Exception as exc:
        logger.error(f"Failed to create view: {exc}")
        error_msg = f"Failed to create view: {str(exc)}"
        return {
            "status": "error",
            "message": error_msg,
            "sql": view_sql,
        }


def _convert_matches_to_mappings(matches: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Convert schema matching results to fusion view mappings format."""
    return [
        {
            "global": match.get("source_col"),  # Use source as global name
            "source_a": match.get("source_col"),
            "source_b": match.get("target_col"),
        }
        for match in matches
    ]


def _quote_join_key(col: str, alias: str) -> str:
    """Quote join key identifier, handling nested fields."""
    if "." in col and not col.startswith('"'):
        # Nested field - quote each level
        parts = col.split(".")
        quoted_parts = [f'"{part}"' for part in parts]
        return f"{alias}.{'.'.join(quoted_parts)}"
    return f'{alias}."{col}"'


def _should_cast_join_keys(
    source_a: dict[str, str],
    source_b: dict[str, str],
    join_key_a: str,
    join_key_b: str,
) -> tuple[bool, str, str]:
    """
    Determine if join keys need type casting.

    Returns:
        Tuple of (should_cast, type_a, type_b)
    """
    try:
        # Fetch column types from both tables
        type_map_a = get_column_type_map(
            source_a["catalog"],
            source_a["schema"],
            source_a["table"],
        )
        type_map_b = get_column_type_map(
            source_b["catalog"],
            source_b["schema"],
            source_b["table"],
        )

        type_a = type_map_a.get(join_key_a, "")
        type_b = type_map_b.get(join_key_b, "")

        # If we have both types and they differ, casting is needed
        if type_a and type_b:
            # Normalize types for comparison (remove precision/scale)
            normalized_type_a = normalize_trino_type(type_a)
            normalized_type_b = normalize_trino_type(type_b)

            if normalized_type_a != normalized_type_b:
                logger.info(
                    f"Type mismatch detected for join keys: {join_key_a} ({type_a}) vs {join_key_b} ({type_b}). "
                    "Casting both to VARCHAR for compatibility."
                )
                return True, type_a, type_b

        # Check for MongoDB _id (fallback)
        is_mongo_id_join = (source_b.get("catalog") == "mongo" and join_key_b == "_id") or (
            source_a.get("catalog") == "mongo" and join_key_a == "_id"
        )
        if is_mongo_id_join:
            logger.info("MongoDB _id detected in join. Casting both keys to VARCHAR.")
            return True, type_a, type_b

        return False, type_a, type_b

    except Exception as exc:
        logger.warning(f"Failed to fetch column types for join condition: {exc}")
        # Fallback: check for MongoDB _id
        is_mongo_id_join = (source_b.get("catalog") == "mongo" and join_key_b == "_id") or (
            source_a.get("catalog") == "mongo" and join_key_a == "_id"
        )
        return is_mongo_id_join, "", ""


def _build_join_condition(
    source_a: dict[str, str],
    source_b: dict[str, str],
    join_key_a: str,
    join_key_b: str,
) -> str:
    """
    Build join condition with automatic type casting for compatibility.

    Fetches actual column types from both tables and casts to VARCHAR
    if types don't match, ensuring join compatibility.
    """
    join_key_a_expr = _quote_join_key(join_key_a, "p")
    join_key_b_expr = _quote_join_key(join_key_b, "m")

    # Check if type casting is needed
    should_cast, type_a, type_b = _should_cast_join_keys(source_a, source_b, join_key_a, join_key_b)

    if should_cast:
        join_key_a_expr = f"CAST({join_key_a_expr} AS VARCHAR)"
        join_key_b_expr = f"CAST({join_key_b_expr} AS VARCHAR)"

    return f"{join_key_a_expr} = {join_key_b_expr}"


def generate_fusion_from_matches(
    view_name: str,
    matches: list[dict[str, Any]],
    source_a: dict[str, str],
    source_b: dict[str, str],
    join_key_a: str = "id",
    join_key_b: str = "_id",
    enable_type_coercion: bool = True,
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
        enable_type_coercion: Whether to enable type coercion for UNION ALL (default: True)

    Returns:
        Dictionary with fusion result
    """
    # Convert matches to mappings format
    mappings = _convert_matches_to_mappings(matches)

    # Generate join condition with type casting for compatibility
    join_condition = _build_join_condition(source_a, source_b, join_key_a, join_key_b)

    # Generate SQL
    view_sql = generate_view_sql(
        view_name=view_name,
        mappings=mappings,
        source_a=source_a,
        source_b=source_b,
        join_condition=join_condition,
        enable_type_coercion=enable_type_coercion,
    )

    # Apply fusion
    result = apply_fusion(view_sql, validate=True)

    # Persist fusion view metadata if creation was successful
    if result["status"] == "success":
        try:
            from src.core.fusion.fusion_persistence import persist_fusion_view
            from src.core.infrastructure.config import settings

            # Determine fusion type (JOIN if join_condition exists, UNION otherwise)
            fusion_type = "join" if join_condition else "union"
            sources = [source_a, source_b]
            join_keys = (
                [{"source": "a", "column": join_key_a}, {"source": "b", "column": join_key_b}]
                if join_condition
                else None
            )

            persist_result = persist_fusion_view(
                view_name=view_name,
                fusion_type=fusion_type,
                sources=sources,
                matches=matches,
                view_sql=view_sql,
                view_catalog=settings.view_catalog,
                view_schema=settings.view_schema,
                join_keys=join_keys,
                enable_type_coercion=enable_type_coercion,
            )
            if persist_result["status"] == "error":
                logger.warning(
                    f"View created but metadata persistence failed: {persist_result['message']}",
                )
        except Exception as exc:
            logger.warning(f"View created but metadata persistence failed: {exc}")

    return result


def update_fusion_view(
    view_name: str,
    mappings: list[dict[str, Any]],
    source_a: dict[str, str],
    source_b: dict[str, str],
    join_condition: str | None = None,
    enable_type_coercion: bool = True,
) -> dict[str, Any]:
    """
    Update an existing fusion view with new configuration.

    This is essentially the same as creating a view (CREATE OR REPLACE VIEW),
    but provides a dedicated function for clarity.

    Args:
        view_name: Name of the view to update
        mappings: List of column mappings
        source_a: Source A definition
        source_b: Source B definition
        join_condition: Optional JOIN condition
        enable_type_coercion: Whether to enable type coercion for UNION ALL

    Returns:
        Dictionary with update result
    """
    # Generate new SQL (CREATE OR REPLACE will handle the update)
    view_sql = generate_view_sql(
        view_name=view_name,
        mappings=mappings,
        source_a=source_a,
        source_b=source_b,
        join_condition=join_condition,
        enable_type_coercion=enable_type_coercion,
    )

    # Apply fusion (will replace existing view)
    result = apply_fusion(view_sql, validate=True)
    if result["status"] == "success":
        result["message"] = f"View {view_name} updated successfully"
    return result


# Note: Multi-source fusion (3+ sources) is implemented in fusion_multi_source.py
# Use generate_multi_source_fusion() for 3+ sources, or generate_fusion_from_matches() for 2 sources
