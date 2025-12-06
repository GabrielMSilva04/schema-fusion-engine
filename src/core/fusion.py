"""Fusion Engine - Generate Trino views for federated queries."""

import logging
import re
from typing import Any

from src.core.config import settings
from src.core.trino_client import trino_client

logger = logging.getLogger(__name__)

# Type coercion mapping: maps Trino types to a common type for UNION ALL
TYPE_COERCION_MAP: dict[str, str] = {
    # Numeric types -> DOUBLE
    "tinyint": "DOUBLE",
    "smallint": "DOUBLE",
    "integer": "DOUBLE",
    "bigint": "DOUBLE",
    "decimal": "DOUBLE",
    "real": "DOUBLE",
    "double": "DOUBLE",
    # String types -> VARCHAR
    "varchar": "VARCHAR",
    "char": "VARCHAR",
    "varbinary": "VARCHAR",
    # Date/time types -> TIMESTAMP
    "date": "TIMESTAMP",
    "time": "TIMESTAMP",
    "timestamp": "TIMESTAMP",
    # Boolean -> BOOLEAN
    "boolean": "BOOLEAN",
    # JSON -> JSON
    "json": "JSON",
    # MongoDB ObjectId -> VARCHAR
    "objectid": "VARCHAR",
    # Arrays -> JSON
    "array": "JSON",
    # Maps -> JSON
    "map": "JSON",
}


def normalize_trino_type(type_str: str) -> str:
    """
    Normalize Trino type string to base type for coercion.

    Args:
        type_str: Trino type string (e.g., 'varchar(255)', 'array(varchar)')

    Returns:
        Base type name (e.g., 'varchar', 'array')
    """
    if not type_str:
        return "VARCHAR"  # Default to VARCHAR for unknown types

    type_str_lower = type_str.lower().strip()

    # Remove size/precision (e.g., 'varchar(255)' -> 'varchar')
    base_type = re.sub(r"\([^)]*\)", "", type_str_lower)

    # Handle parameterized types (e.g., 'array(varchar)' -> 'array')
    if "." in base_type:
        base_type = base_type.split(".")[-1]

    # Extract base type from complex types
    if base_type.startswith("array"):
        return "array"
    if base_type.startswith("map"):
        return "map"
    if base_type.startswith("row"):
        return "json"  # Convert ROW to JSON

    return base_type


def get_common_type(type_a: str, type_b: str) -> str:
    """
    Determine common type for two Trino types for UNION ALL coercion.

    Args:
        type_a: Type from source A
        type_b: Type from source B

    Returns:
        Common type to cast both columns to
    """
    norm_a = normalize_trino_type(type_a)
    norm_b = normalize_trino_type(type_b)

    # If types are the same, use that type
    if norm_a == norm_b:
        coerced = TYPE_COERCION_MAP.get(norm_a, "VARCHAR")
        return coerced

    # Get coercion targets
    coerced_a = TYPE_COERCION_MAP.get(norm_a, "VARCHAR")
    coerced_b = TYPE_COERCION_MAP.get(norm_b, "VARCHAR")

    # If both map to the same type, use it
    if coerced_a == coerced_b:
        return coerced_a

    # Priority: VARCHAR > DOUBLE > TIMESTAMP > BOOLEAN > JSON
    priority = ["VARCHAR", "DOUBLE", "TIMESTAMP", "BOOLEAN", "JSON"]
    for ptype in priority:
        if coerced_a == ptype or coerced_b == ptype:
            return ptype

    # Default to VARCHAR
    return "VARCHAR"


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
        return {
            col["name"]: col["type"] for col in table_info.get("columns", [])
        }
    except Exception as exc:
        logger.warning(
            f"Failed to fetch column types for {catalog}.{schema}.{table}: {exc}",
        )
        return {}


def validate_sql(sql: str) -> tuple[bool, str]:
    """
    Validate SQL statement before execution.

    Performs basic syntax checks and security validations.

    Args:
        sql: SQL statement to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not sql or not sql.strip():
        return False, "SQL statement is empty"

    sql_upper = sql.upper().strip()

    # Check for dangerous operations
    dangerous_keywords = [
        "DROP DATABASE",
        "DROP SCHEMA",
        "TRUNCATE",
        "DELETE FROM",
        "UPDATE",
        "INSERT INTO",
        "ALTER TABLE",
        "CREATE TABLE",
    ]

    # Allow CREATE VIEW and DROP VIEW (these are expected)
    is_view_statement = sql_upper.startswith("CREATE VIEW") or sql_upper.startswith("DROP VIEW")
    
    if is_view_statement:
        # Additional validation for CREATE VIEW
        if sql_upper.startswith("CREATE VIEW"):
            # Check for basic structure
            if "AS" not in sql_upper:
                return False, "CREATE VIEW must contain AS clause"
            if "SELECT" not in sql_upper:
                return False, "CREATE VIEW must contain SELECT statement"
    else:
        # Check for dangerous operations (only for non-view statements)
        for keyword in dangerous_keywords:
            if keyword in sql_upper:
                return False, f"SQL contains dangerous operation: {keyword}"

    # Check for balanced parentheses (for all statements)
    if sql.count("(") != sql.count(")"):
        return False, "SQL has unbalanced parentheses"

    return True, ""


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
            if source_a_col and source_b_col:
                select_parts_a.append(
                    f"COALESCE(p.{source_a_col}, m.{source_b_col}) AS {global_name}",
                )
            elif source_a_col:
                select_parts_a.append(f"p.{source_a_col} AS {global_name}")
            elif source_b_col:
                select_parts_a.append(f"m.{source_b_col} AS {global_name}")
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
                    common_type = get_common_type(type_a, type_b)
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
        enable_type_coercion=enable_type_coercion,
    )

    # Apply fusion
    result = apply_fusion(view_sql, validate=True)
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


# TODO: Add support for multiple sources (more than 2)
