"""Multi-source fusion engine (3+ sources support).

This module provides functionality for creating fusion views that combine
data from 3 or more sources using JOIN or UNION ALL operations.
"""

import logging
from typing import Any

from src.core.fusion.fusion import (
    apply_fusion,
    get_column_type_map,
)
from src.core.infrastructure.config import settings

logger = logging.getLogger(__name__)


def generate_multi_source_fusion(
    view_name: str,
    sources: list[dict[str, str]],
    matches: list[dict[str, Any]],
    join_keys: list[dict[str, str]] | None = None,
    fusion_type: str = "join",
    enable_type_coercion: bool = True,
) -> dict[str, Any]:
    """
    Generate and apply fusion view from multiple sources (3+).

    Args:
        view_name: Name for the generated view
        sources: List of source definitions [{catalog, schema, table, alias}]
        matches: List of column matches across all sources
        join_keys: List of join key definitions for each source
        fusion_type: 'join' for vertical partitioning or 'union' for horizontal
        enable_type_coercion: Whether to enable type coercion for UNION ALL

    Returns:
        Dictionary with fusion result containing status, message, and SQL
    """
    try:
        # 1. Validate sources
        is_valid, error_msg = validate_multi_source_sources(sources)
        if not is_valid:
            return {
                "status": "error",
                "message": f"Source validation failed: {error_msg}",
                "view_name": view_name,
                "sql": None,
            }

        # 2. Validate matches structure
        if not matches:
            return {
                "status": "error",
                "message": "No column matches provided",
                "view_name": view_name,
                "sql": None,
            }

        # 3. Handle join keys
        if fusion_type == "join":
            if not join_keys:
                # Try to auto-detect join keys
                join_keys = find_multi_source_join_keys(sources, matches)
                if not join_keys:
                    return {
                        "status": "error",
                        "message": "Join keys required for JOIN fusion type. Provide join_keys or ensure ID columns exist in all sources.",
                        "view_name": view_name,
                        "sql": None,
                    }

            # Validate join keys cover all sources
            source_aliases = {s["alias"] for s in sources}
            join_key_sources = {jk["source"] for jk in join_keys}
            if source_aliases != join_key_sources:
                missing = source_aliases - join_key_sources
                return {
                    "status": "error",
                    "message": f"Join keys missing for sources: {', '.join(missing)}",
                    "view_name": view_name,
                    "sql": None,
                }

        # 4. Generate SQL based on fusion_type
        if fusion_type == "join":
            view_sql = generate_multi_source_join_sql(
                view_name=view_name,
                sources=sources,
                matches=matches,
                join_keys=join_keys or [],
            )
        elif fusion_type == "union":
            view_sql = generate_multi_source_union_sql(
                view_name=view_name,
                sources=sources,
                matches=matches,
                enable_type_coercion=enable_type_coercion,
            )
        else:
            return {
                "status": "error",
                "message": f"Invalid fusion_type: {fusion_type}. Must be 'join' or 'union'",
                "view_name": view_name,
                "sql": None,
            }

        # 5. Apply view to Trino
        result = apply_fusion(view_sql, validate=True)
        result["view_name"] = view_name

        # 6. Persist fusion view metadata if creation was successful
        if result["status"] == "success":
            try:
                from src.core.fusion.fusion_persistence import persist_fusion_view
                from src.core.infrastructure.config import settings

                persist_result = persist_fusion_view(
                    view_name=view_name,
                    fusion_type=fusion_type,
                    sources=sources,
                    matches=matches,
                    view_sql=view_sql,
                    view_catalog=settings.view_catalog,
                    view_schema=settings.view_schema,
                    join_keys=join_keys if fusion_type == "join" else None,
                    enable_type_coercion=enable_type_coercion,
                )
                if persist_result["status"] == "error":
                    logger.warning(
                        f"View created but metadata persistence failed: {persist_result['message']}",
                    )
            except Exception as exc:
                logger.warning(f"View created but metadata persistence failed: {exc}")

        return result

    except Exception as exc:
        logger.exception(f"Error generating multi-source fusion view {view_name}")
        return {
            "status": "error",
            "message": f"Failed to generate fusion view: {str(exc)}",
            "view_name": view_name,
            "sql": None,
        }


def _build_join_cast_expr(source: dict[str, str], alias: str, column: str) -> str:
    """Build join expression with MongoDB ObjectId casting if needed.

    Args:
        source: Source definition with catalog info
        alias: Source alias
        column: Column name

    Returns:
        Expression string with CAST if needed
    """
    expr = f"{alias}.{column}"
    if source.get("catalog") == "mongo" and column == "_id":
        return f"CAST({expr} AS VARCHAR)"
    return expr


def _build_multi_source_join_conditions(
    sources: list[dict[str, str]],
    join_key_map: dict[str, str],
) -> list[str]:
    """Build JOIN conditions for multi-source fusion.

    Args:
        sources: List of source definitions
        join_key_map: Map of source alias to join key column

    Returns:
        List of JOIN condition strings
    """
    join_conditions = []
    first_source = sources[0]
    first_alias = first_source["alias"]
    first_join_key = join_key_map.get(first_alias)

    for source in sources[1:]:
        alias = source["alias"]
        join_key = join_key_map.get(alias)

        if not join_key:
            raise ValueError(f"Join key not found for source: {alias}")

        # Build expressions with MongoDB casting
        first_expr = _build_join_cast_expr(first_source, first_alias, first_join_key)
        join_expr = _build_join_cast_expr(source, alias, join_key)

        # Ensure both sides have same type
        if "CAST" in first_expr and "CAST" not in join_expr:
            join_expr = f"CAST({alias}.{join_key} AS VARCHAR)"
        elif "CAST" in join_expr and "CAST" not in first_expr:
            first_expr = f"CAST({first_alias}.{first_join_key} AS VARCHAR)"

        join_conditions.append(f"{first_expr} = {join_expr}")

    return join_conditions


def generate_multi_source_join_sql(
    view_name: str,
    sources: list[dict[str, str]],
    matches: list[dict[str, Any]],
    join_keys: list[dict[str, str]],
) -> str:
    """
    Generate SQL for multi-source JOIN fusion view.

    Args:
        view_name: Name for the view
        sources: List of source definitions
        matches: Column matches across sources
        join_keys: Join key columns for each source [{source: alias, column: name}]

    Returns:
        SQL CREATE VIEW statement
    """
    # Build source references with aliases
    source_refs = []
    join_key_map = {jk["source"]: jk["column"] for jk in join_keys}

    for source in sources:
        alias = source["alias"]
        ref = f"{source['catalog']}.{source['schema']}.{source['table']}"
        source_refs.append(f"{ref} {alias}")

    # Build JOIN conditions using helper
    join_conditions = _build_multi_source_join_conditions(sources, join_key_map)

    # Build SELECT clause from matches
    select_parts = []
    for match in matches:
        global_name = match.get("global")
        mappings = match.get("mappings", [])

        # Find columns from all sources
        col_expressions = []
        for mapping in mappings:
            source_alias = mapping.get("source")
            column = mapping.get("column")
            if source_alias and column:
                col_expressions.append(f"{source_alias}.{column}")

        if col_expressions:
            # Use COALESCE to prefer first non-NULL value
            select_parts.append(f"COALESCE({', '.join(col_expressions)}) AS {global_name}")

    # Build FROM clause with JOINs
    from_clause = f"FROM {source_refs[0]}"
    for i, (source_ref, join_cond) in enumerate(zip(source_refs[1:], join_conditions), start=1):
        from_clause += f"\n        JOIN {source_ref} ON {join_cond}"

    # Construct full SQL
    view_catalog = settings.view_catalog
    view_schema = settings.view_schema
    # Extract separator to avoid backslash in f-string expression
    separator = ",\n        "
    sql = f"""
    CREATE OR REPLACE VIEW {view_catalog}.{view_schema}.{view_name} AS
    SELECT
        {separator.join(select_parts)}
    {from_clause}
    """

    return sql.strip()


def _infer_common_type_from_mappings(
    mappings: list[dict[str, Any]],
    type_maps: dict[str, dict[str, str]],
) -> str:
    """Infer common type from other source mappings.

    Args:
        mappings: List of column mappings
        type_maps: Type maps for all sources

    Returns:
        Common type string
    """
    from src.utils.type_converters import TYPE_COERCION_MAP, normalize_trino_type

    for other_mapping in mappings:
        other_source = other_mapping.get("source")
        other_col = other_mapping.get("column")
        if other_source and other_col and other_source in type_maps:
            other_type = type_maps[other_source].get(other_col, "VARCHAR")
            normalized = normalize_trino_type(other_type)
            return TYPE_COERCION_MAP.get(normalized, "VARCHAR")
    return "VARCHAR"


def _build_union_column_expr(
    source: dict[str, str],
    alias: str,
    match: dict[str, Any],
    type_maps: dict[str, dict[str, str]],
    enable_type_coercion: bool,
) -> str:
    """Build column expression for a source in UNION ALL.

    Args:
        source: Source definition
        alias: Source alias
        match: Column match definition
        type_maps: Type maps for all sources
        enable_type_coercion: Whether to enable type coercion

    Returns:
        Column expression string
    """
    from src.utils.type_converters import TYPE_COERCION_MAP, normalize_trino_type

    global_name = match.get("global")
    mappings = match.get("mappings", [])

    # Find column for this source
    source_mapping = next(
        (m for m in mappings if m.get("source") == alias),
        None,
    )

    if source_mapping:
        column = source_mapping.get("column")
        if column:
            # Get type for this column
            col_type = type_maps.get(alias, {}).get(column, "VARCHAR")
            normalized_type = normalize_trino_type(col_type)
            common_type = TYPE_COERCION_MAP.get(normalized_type, "VARCHAR")

            if enable_type_coercion and normalized_type != common_type:
                return f"CAST({alias}.{column} AS {common_type}) AS {global_name}"
            else:
                return f"{alias}.{column} AS {global_name}"
        else:
            # Column mapping exists but no column name
            return f"CAST(NULL AS VARCHAR) AS {global_name}"
    else:
        # Column not in this source - infer type from other sources
        common_type = _infer_common_type_from_mappings(mappings, type_maps)
        return f"CAST(NULL AS {common_type}) AS {global_name}"


def generate_multi_source_union_sql(
    view_name: str,
    sources: list[dict[str, str]],
    matches: list[dict[str, Any]],
    enable_type_coercion: bool = True,
) -> str:
    """
    Generate SQL for multi-source UNION ALL fusion view.

    Args:
        view_name: Name for the view
        sources: List of source definitions
        matches: Column matches across sources
        enable_type_coercion: Enable type coercion for compatible types

    Returns:
        SQL CREATE VIEW statement
    """
    # Get column type maps for all sources
    type_maps: dict[str, dict[str, str]] = {}
    if enable_type_coercion:
        for source in sources:
            alias = source["alias"]
            type_maps[alias] = get_column_type_map(
                source["catalog"],
                source["schema"],
                source["table"],
            )

    # Build SELECT clauses for each source
    # All SELECT clauses must have the same columns in the same order
    select_clauses = []

    for source in sources:
        alias = source["alias"]
        select_parts = []

        for match in matches:
            # Build column expression using helper
            col_expr = _build_union_column_expr(
                source, alias, match, type_maps, enable_type_coercion
            )
            select_parts.append(col_expr)

        select_clauses.append(f"SELECT {', '.join(select_parts)}")

    # Build FROM clauses for each source
    from_clauses = []
    for source in sources:
        alias = source["alias"]
        ref = f"{source['catalog']}.{source['schema']}.{source['table']}"
        from_clauses.append(f"FROM {ref} {alias}")

    # Combine SELECT and FROM clauses
    union_parts = []
    for i, (select_clause, from_clause) in enumerate(zip(select_clauses, from_clauses)):
        union_parts.append(f"{select_clause}\n        {from_clause}")

    union_chain = "\n        UNION ALL\n        ".join(union_parts)

    # Construct full SQL
    view_catalog = settings.view_catalog
    view_schema = settings.view_schema
    sql = f"""
    CREATE OR REPLACE VIEW {view_catalog}.{view_schema}.{view_name} AS
    {union_chain}
    """

    return sql.strip()


def _validate_source_fields(sources: list[dict[str, str]]) -> tuple[bool, str]:
    """Validate that all sources have required fields with non-empty values.

    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = {"catalog", "schema", "table", "alias"}
    for i, source in enumerate(sources):
        missing = required_fields - set(source.keys())
        if missing:
            return False, f"Source {i + 1} missing required fields: {', '.join(missing)}"

        # Check for empty values
        for field in required_fields:
            if not source.get(field):
                return False, f"Source {i + 1} has empty {field}"

    return True, ""


def _check_duplicate_aliases(sources: list[dict[str, str]]) -> tuple[bool, str]:
    """Check for duplicate aliases in source definitions.

    Returns:
        Tuple of (is_valid, error_message)
    """
    aliases = [s["alias"] for s in sources]
    if len(aliases) != len(set(aliases)):
        duplicates = [a for a in aliases if aliases.count(a) > 1]
        return False, f"Duplicate aliases found: {', '.join(set(duplicates))}"
    return True, ""


def validate_multi_source_sources(sources: list[dict[str, str]]) -> tuple[bool, str]:
    """
        Validate multi-source definitions.

        Args:
    ```
            sources: List of source definitions

        Returns:
            Tuple of (is_valid, error_message)
    """
    if len(sources) < 2:
        return False, "At least 2 sources required for fusion"
    if len(sources) > 10:  # Configurable limit
        return False, "Maximum 10 sources supported"

    # Validate required fields using helper
    is_valid, error_msg = _validate_source_fields(sources)
    if not is_valid:
        return False, error_msg

    # Check for duplicate aliases using helper
    is_valid, error_msg = _check_duplicate_aliases(sources)
    if not is_valid:
        return False, error_msg

    # Validate tables exist in Trino (optional - can be slow)
    # We'll skip this for now and let Trino handle errors during view creation

    return True, ""


def find_multi_source_join_keys(
    sources: list[dict[str, str]],
    matches: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """
    Automatically detect join keys across multiple sources.

    Args:
        sources: List of source definitions
        matches: Column matches across sources

    Returns:
        List of join key definitions [{source: alias, column: name}]
    """
    # Common ID column patterns (priority order)
    id_patterns = [
        "id",
        "_id",
        "user_id",
        "customer_id",
        "account_id",
        "entity_id",
        "record_id",
    ]

    # Build a map of source aliases
    source_aliases = {s["alias"] for s in sources}

    # Look for matches that contain ID-like columns
    candidate_keys: list[dict[str, str]] = []

    for match in matches:
        global_name = match.get("global", "").lower()
        mappings = match.get("mappings", [])

        # Check if this match looks like an ID column
        is_id_column = any(pattern in global_name for pattern in id_patterns)

        if is_id_column:
            # Check if this column exists in all sources
            source_columns = {}
            for mapping in mappings:
                source_alias = mapping.get("source")
                column = mapping.get("column")
                if source_alias and column and source_alias in source_aliases:
                    source_columns[source_alias] = column

            # If found in all sources, it's a candidate
            if len(source_columns) == len(sources):
                for source_alias, column in source_columns.items():
                    candidate_keys.append({"source": source_alias, "column": column})
                # Return first valid candidate (highest priority)
                return candidate_keys

    # If no ID column found in all sources, try to find any common column
    # Group matches by how many sources they appear in
    match_coverage: dict[int, list[dict[str, Any]]] = {}
    for match in matches:
        mappings = match.get("mappings", [])
        source_count = len([m for m in mappings if m.get("source") in source_aliases])
        if source_count not in match_coverage:
            match_coverage[source_count] = []
        match_coverage[source_count].append(match)

    # Prefer matches that appear in all sources
    for count in sorted(match_coverage.keys(), reverse=True):
        if count == len(sources):
            # Found a column in all sources
            best_match = match_coverage[count][0]
            mappings = best_match.get("mappings", [])
            for mapping in mappings:
                source_alias = mapping.get("source")
                column = mapping.get("column")
                if source_alias and column and source_alias in source_aliases:
                    candidate_keys.append({"source": source_alias, "column": column})
            if candidate_keys:
                return candidate_keys

    # No suitable join keys found
    return []
