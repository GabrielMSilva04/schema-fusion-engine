"""Schema Matching Engine - Automatic column matching across data sources."""

import hashlib
import json
import logging
import re
from typing import Any

from Levenshtein import ratio

from src.core.query.trino_client import trino_client
from src.exceptions.matching import ColumnFetchError
from src.utils.constants import ID_PATTERNS, TYPE_COMPATIBILITY

logger = logging.getLogger(__name__)


def fetch_columns(catalog: str, schema: str, table: str) -> list[str]:
    """
    Fetch column names from a table using Trino.

    Args:
        catalog: Catalog name (e.g., 'postgres', 'mongo')
        schema: Schema name (e.g., 'public', 'testdb')
        table: Table name

    Returns:
        List of column names
    """
    try:
        table_info = trino_client.get_table_info(catalog, schema, table)
        return [col["name"] for col in table_info["columns"]]
    except Exception as exc:
        logger.error(
            f"Failed to fetch columns for {catalog}.{schema}.{table}: {exc}",
        )
        raise ColumnFetchError(
            f"Failed to fetch columns for {catalog}.{schema}.{table}",
            details={"catalog": catalog, "schema": schema, "table": table},
        ) from exc


def fetch_columns_with_types(
    catalog: str,
    schema: str,
    table: str,
) -> dict[str, str]:
    """
    Fetch column names and types from a table using Trino.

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
        logger.error(
            f"Failed to fetch columns with types for {catalog}.{schema}.{table}: {exc}",
        )
        return {}


def normalize_type_for_matching(type_str: str) -> str:
    """
    Normalize Trino type string for type-aware matching.

    Args:
        type_str: Trino type string (e.g., 'varchar(255)', 'integer')

    Returns:
        Normalized base type
    """
    if not type_str:
        return "unknown"

    type_lower = type_str.lower().strip()

    # Remove size/precision
    base_type = re.sub(r"\([^)]*\)", "", type_lower)

    # Extract base type from parameterized types
    if "." in base_type:
        base_type = base_type.split(".")[-1]

    # Map to compatibility groups
    for group, types in TYPE_COMPATIBILITY.items():
        for t in types:
            if base_type.startswith(t):
                return group

    return base_type


def are_types_compatible(type_a: str, type_b: str) -> bool:
    """
    Check if two types are compatible for matching.

    Args:
        type_a: Type from source A
        type_b: Type from source B

    Returns:
        True if types are compatible
    """
    norm_a = normalize_type_for_matching(type_a)
    norm_b = normalize_type_for_matching(type_b)

    # Exact match
    if norm_a == norm_b:
        return True

    # Check compatibility groups
    for group, types in TYPE_COMPATIBILITY.items():
        if norm_a in types and norm_b in types:
            return True

    return False


def is_id_column(column_name: str) -> bool:
    """
    Check if a column name matches common ID column patterns.

    Args:
        column_name: Column name to check

    Returns:
        True if column appears to be an ID column
    """
    col_lower = column_name.lower()
    return any(re.match(pattern, col_lower) for pattern in ID_PATTERNS)


def detect_join_keys(
    cols_a: list[str],
    cols_b: list[str],
    type_map_a: dict[str, str] | None = None,
    type_map_b: dict[str, str] | None = None,
) -> tuple[str | None, str | None]:
    """
    Automatically detect potential join keys between two tables.

    Args:
        cols_a: Column names from source A
        cols_b: Column names from source B
        type_map_a: Optional type map for source A
        type_map_b: Optional type map for source B

    Returns:
        Tuple of (join_key_a, join_key_b) or (None, None) if not found
    """
    # Find ID columns in both sources
    id_cols_a = [col for col in cols_a if is_id_column(col)]
    id_cols_b = [col for col in cols_b if is_id_column(col)]

    # Try to match ID columns by name similarity
    for col_a in id_cols_a:
        for col_b in id_cols_b:
            # Check name similarity
            similarity = ratio(col_a.lower(), col_b.lower())
            if similarity >= 0.7:  # High similarity threshold for IDs
                # If types are available, check compatibility
                if type_map_a and type_map_b:
                    type_a = type_map_a.get(col_a, "")
                    type_b = type_map_b.get(col_b, "")
                    if are_types_compatible(type_a, type_b):
                        return col_a, col_b
                else:
                    return col_a, col_b

    # Fallback: try exact name match for common ID patterns
    for col_a in id_cols_a:
        for col_b in id_cols_b:
            if col_a.lower() == col_b.lower():
                return col_a, col_b

    # If no ID columns found, try matching any columns with high similarity
    # that are likely to be keys (e.g., "user_id", "customer_id")
    for col_a in cols_a:
        if is_id_column(col_a):
            for col_b in cols_b:
                if is_id_column(col_b):
                    similarity = ratio(col_a.lower(), col_b.lower())
                    if similarity >= 0.8:
                        return col_a, col_b

    return None, None


def flatten_column_names(columns: list[str]) -> dict[str, str]:
    """
    Flatten nested column names for matching purposes.

    Extracts the last component of nested paths (e.g., 'profile.fullName' -> 'fullName')
    while preserving the original full path.

    Args:
        columns: List of column names (may include nested paths like 'profile.age')

    Returns:
        Dictionary mapping original column names to flattened names
    """
    flattened = {}
    for col in columns:
        if "." in col:
            # Extract last part of nested path
            flat_name = col.split(".")[-1]
            flattened[col] = flat_name
        else:
            # Non-nested column, use as-is
            flattened[col] = col
    return flattened


def _get_instance_matches(
    instance_based: bool,
    catalog_a: str | None,
    schema_a: str | None,
    table_a: str | None,
    source_a_cols: list[str],
    catalog_b: str | None,
    schema_b: str | None,
    table_b: str | None,
    source_b_cols: list[str],
    threshold: float,
    instance_sample_size: int,
) -> dict[tuple[str, str], float]:
    """Get instance-based matches if enabled."""
    instance_matches: dict[tuple[str, str], float] = {}
    if not (
        instance_based and catalog_a and schema_a and table_a and catalog_b and schema_b and table_b
    ):
        return instance_matches

    try:
        from src.core.matching.instance_matching import find_instance_matches

        instance_results = find_instance_matches(
            catalog_a,
            schema_a,
            table_a,
            source_a_cols,
            catalog_b,
            schema_b,
            table_b,
            source_b_cols,
            threshold=max(0.3, threshold - 0.2),
            sample_size=instance_sample_size,
        )
        for match in instance_results:
            instance_matches[(match["source_col"], match["target_col"])] = match["confidence"]
    except Exception as exc:
        logger.warning(f"Instance-based matching failed, falling back to schema-based: {exc}")

    return instance_matches


def _calculate_schema_score(
    name_score: float,
    type_aware: bool,
    type_map_a: dict[str, str] | None,
    type_map_b: dict[str, str] | None,
    type_a: str,
    type_b: str,
) -> float:
    """Calculate schema-based matching score with optional type awareness."""
    if not (type_aware and type_map_a and type_map_b and type_a and type_b):
        return name_score

    if are_types_compatible(type_a, type_b):
        # Boost score for compatible types
        return min(1.0, name_score + 0.1)
    else:
        # Penalize incompatible types
        return max(0.0, name_score - 0.2)


def _calculate_combined_score(
    schema_score: float,
    instance_based: bool,
    col_a: str,
    col_b: str,
    instance_matches: dict[tuple[str, str], float],
) -> float:
    """Calculate combined score from schema and instance matching."""
    if instance_based and (col_a, col_b) in instance_matches:
        instance_score = instance_matches[(col_a, col_b)]
        # Weighted combination: 60% schema, 40% instance
        return 0.6 * schema_score + 0.4 * instance_score
    return schema_score


def _create_match_result(
    col_a: str,
    best_match: str,
    best_score: float,
    best_name_score: float,
    instance_based: bool,
    instance_matches: dict[tuple[str, str], float],
    type_aware: bool,
    type_map_a: dict[str, str] | None,
    type_map_b: dict[str, str] | None,
    type_a: str,
    best_type_b: str,
) -> dict[str, Any]:
    """Create a match result dictionary."""
    match_type = (
        "combined" if instance_based and (col_a, best_match) in instance_matches else "schema"
    )

    type_match = None
    if type_aware and type_map_a and type_map_b and type_a and best_type_b:
        type_match = are_types_compatible(type_a, best_type_b)

    return {
        "source_col": col_a,
        "target_col": best_match,
        "confidence": round(best_score, 3),
        "match_type": match_type,
        "type_match": type_match,
        "similarity_score": round(best_name_score, 3),
    }


def find_matches(
    source_a_cols: list[str],
    source_b_cols: list[str],
    threshold: float = 0.8,
    type_map_a: dict[str, str] | None = None,
    type_map_b: dict[str, str] | None = None,
    type_aware: bool = True,
    instance_based: bool = False,
    catalog_a: str | None = None,
    schema_a: str | None = None,
    table_a: str | None = None,
    catalog_b: str | None = None,
    schema_b: str | None = None,
    table_b: str | None = None,
    instance_sample_size: int = 1000,
) -> list[dict[str, Any]]:
    """
    Compare two lists of columns and return likely matches.

    Uses schema-based matching (Levenshtein distance) and optionally
    instance-based matching (data content analysis).

    Args:
        source_a_cols: List of column names from source A
        source_b_cols: List of column names from source B
        threshold: Minimum confidence score (0.0 to 1.0) to consider a match
        type_map_a: Optional type map for source A columns
        type_map_b: Optional type map for source B columns
        type_aware: Whether to consider column types when matching (default: True)
        instance_based: Whether to use instance-based matching (default: False)
        catalog_a: Source catalog (required for instance-based matching)
        schema_a: Source schema (required for instance-based matching)
        table_a: Source table (required for instance-based matching)
        catalog_b: Target catalog (required for instance-based matching)
        schema_b: Target schema (required for instance-based matching)
        table_b: Target table (required for instance-based matching)
        instance_sample_size: Sample size for instance-based matching

    Returns:
        List of match dictionaries with source_col, target_col, and confidence
    """
    matches = []
    used_target_cols = set()

    # Get instance-based matches if enabled
    instance_matches: dict[tuple[str, str], float] = {}
    if instance_based and catalog_a and schema_a and table_a and catalog_b and schema_b and table_b:
        try:
            from src.core.matching.instance_matching import find_instance_matches

            instance_results = find_instance_matches(
                catalog_a,
                schema_a,
                table_a,
                source_a_cols,
                catalog_b,
                schema_b,
                table_b,
                source_b_cols,
                threshold=max(0.3, threshold - 0.2),  # Lower threshold for instance matching
                sample_size=instance_sample_size,
            )
            # Create a map for quick lookup: (col_a, col_b) -> instance_score
            for match in instance_results:
                instance_matches[(match["source_col"], match["target_col"])] = match["confidence"]
        except Exception as exc:
            logger.warning(f"Instance-based matching failed, falling back to schema-based: {exc}")

    # Flatten column names for better matching of nested fields
    flat_map_a = flatten_column_names(source_a_cols)
    flat_map_b = flatten_column_names(source_b_cols)

    for col_a in source_a_cols:
        best_match = None
        best_score = 0.0
        best_name_score = 0.0
        best_type_b = ""

        type_a = type_map_a.get(col_a, "") if type_map_a else ""
        flat_a = flat_map_a[col_a]

        for col_b in source_b_cols:
            if col_b in used_target_cols:
                continue  # Avoid duplicate matches

            flat_b = flat_map_b[col_b]

            # Calculate name similarity using flattened names (schema-based)
            # This allows 'profile.fullName' to match 'fullName' or 'name'
            name_score = ratio(flat_a.lower(), flat_b.lower())

            # If type-aware matching is enabled, adjust score based on type compatibility
            if type_aware and type_map_a and type_map_b:
                type_b = type_map_b.get(col_b, "")
                if type_a and type_b:
                    if are_types_compatible(type_a, type_b):
                        # Boost score for compatible types
                        type_boost = 0.1
                        schema_score = min(1.0, name_score + type_boost)
                    else:
                        # Penalize incompatible types
                        type_penalty = 0.2
                        schema_score = max(0.0, name_score - type_penalty)
                else:
                    # No type information, use name similarity only
                    schema_score = name_score
            else:
                # Non-type-aware matching
                schema_score = name_score

            # Combine schema-based and instance-based scores
            if instance_based and (col_a, col_b) in instance_matches:
                instance_score = instance_matches[(col_a, col_b)]
                # Weighted combination: 60% schema, 40% instance
                combined_score = 0.6 * schema_score + 0.4 * instance_score
                if combined_score > best_score:
                    best_score = combined_score
                    best_match = col_b
                    best_name_score = name_score
                    best_type_b = type_map_b.get(col_b, "") if type_map_b else ""
            else:
                # Schema-based only
                if schema_score > best_score:
                    best_score = schema_score
                    best_match = col_b
                    best_name_score = name_score
                    best_type_b = type_map_b.get(col_b, "") if type_map_b else ""

        if best_match and best_score >= threshold:
            match_type = (
                "combined"
                if instance_based and (col_a, best_match) in instance_matches
                else "schema"
            )
            # Check if types are compatible for type_match field
            type_match = None
            if type_aware and type_map_a and type_map_b and type_a and best_type_b:
                type_match = are_types_compatible(type_a, best_type_b)

            matches.append(
                {
                    "source_col": col_a,
                    "target_col": best_match,
                    "confidence": round(best_score, 3),
                    "match_type": match_type,
                    "type_match": type_match,
                    "similarity_score": round(best_name_score, 3),
                },
            )
            used_target_cols.add(best_match)

    return matches


def match_tables(
    catalog_a: str,
    schema_a: str,
    table_a: str,
    catalog_b: str,
    schema_b: str,
    table_b: str,
    threshold: float = 0.8,
    type_aware: bool = True,
    auto_detect_join_keys: bool = True,
    instance_based: bool = False,
    instance_sample_size: int = 1000,
) -> dict[str, Any]:
    """
    Match columns between two tables across different catalogs.

    Supports both schema-based (name similarity) and instance-based (data content) matching.

    Args:
        catalog_a: Source catalog name
        schema_a: Source schema name
        table_a: Source table name
        catalog_b: Target catalog name
        schema_b: Target schema name
        table_b: Target table name
        threshold: Minimum confidence threshold for matches
        type_aware: Whether to use type-aware matching (default: True)
        auto_detect_join_keys: Whether to automatically detect join keys (default: True)
        instance_based: Whether to use instance-based matching (default: False)
        instance_sample_size: Sample size for instance-based matching (default: 1000)

    Returns:
        Dictionary with match results including matches, metadata, and detected join keys
    """
    try:
        # Fetch columns
        cols_a = fetch_columns(catalog_a, schema_a, table_a)
        cols_b = fetch_columns(catalog_b, schema_b, table_b)

        # Fetch types if type-aware matching is enabled
        type_map_a: dict[str, str] | None = None
        type_map_b: dict[str, str] | None = None

        if type_aware:
            type_map_a = fetch_columns_with_types(catalog_a, schema_a, table_a)
            type_map_b = fetch_columns_with_types(catalog_b, schema_b, table_b)

        # Find matches
        matches = find_matches(
            cols_a,
            cols_b,
            threshold,
            type_map_a,
            type_map_b,
            type_aware,
            instance_based=instance_based,
            catalog_a=catalog_a,
            schema_a=schema_a,
            table_a=table_a,
            catalog_b=catalog_b,
            schema_b=schema_b,
            table_b=table_b,
            instance_sample_size=instance_sample_size,
        )

        # Auto-detect join keys
        join_key_a: str | None = None
        join_key_b: str | None = None

        if auto_detect_join_keys:
            join_key_a, join_key_b = detect_join_keys(
                cols_a,
                cols_b,
                type_map_a,
                type_map_b,
            )

        # Format columns with type information
        source_columns = (
            [{"name": col, "type": type_map_a.get(col, "unknown")} for col in cols_a]
            if type_map_a
            else [{"name": col, "type": "unknown"} for col in cols_a]
        )

        target_columns = (
            [{"name": col, "type": type_map_b.get(col, "unknown")} for col in cols_b]
            if type_map_b
            else [{"name": col, "type": "unknown"} for col in cols_b]
        )

        result = {
            "source": {
                "catalog": catalog_a,
                "schema": schema_a,
                "table": table_a,
                "columns": source_columns,
            },
            "target": {
                "catalog": catalog_b,
                "schema": schema_b,
                "table": table_b,
                "columns": target_columns,
            },
            "matches": matches,
            "match_count": len(matches),
            "threshold": threshold,
        }

        # Add detected join keys if found
        # Use direct mapping format: {source_col: target_col}
        if join_key_a and join_key_b:
            result["detected_join_keys"] = {
                join_key_a: join_key_b,
            }

        return result
    except Exception as exc:
        logger.error(f"Failed to match tables: {exc}")
        raise


def generate_cache_key(
    catalog_a: str,
    schema_a: str,
    table_a: str,
    catalog_b: str,
    schema_b: str,
    table_b: str,
    threshold: float,
    type_aware: bool,
) -> str:
    """
    Generate a cache key for match results.

    Args:
        catalog_a: Source catalog
        schema_a: Source schema
        table_a: Source table
        catalog_b: Target catalog
        schema_b: Target schema
        table_b: Target table
        threshold: Confidence threshold
        type_aware: Whether type-aware matching was used

    Returns:
        Cache key string
    """
    key_data = {
        "catalog_a": catalog_a,
        "schema_a": schema_a,
        "table_a": table_a,
        "catalog_b": catalog_b,
        "schema_b": schema_b,
        "table_b": table_b,
        "threshold": threshold,
        "type_aware": type_aware,
    }
    key_str = json.dumps(key_data, sort_keys=True)
    return hashlib.sha256(key_str.encode()).hexdigest()


# Simple in-memory cache for match results
_match_cache: dict[str, dict[str, Any]] = {}


def clear_match_cache() -> None:
    """Clear the match result cache."""
    global _match_cache
    _match_cache.clear()


def match_tables_with_cache(
    catalog_a: str,
    schema_a: str,
    table_a: str,
    catalog_b: str,
    schema_b: str,
    table_b: str,
    threshold: float = 0.8,
    type_aware: bool = True,
    auto_detect_join_keys: bool = True,
    use_cache: bool = True,
    instance_based: bool = False,
    instance_sample_size: int = 1000,
) -> dict[str, Any]:
    """
    Match tables with optional caching.

    Args:
        catalog_a: Source catalog name
        schema_a: Source schema name
        table_a: Source table name
        catalog_b: Target catalog name
        schema_b: Target schema name
        table_b: Target table name
        threshold: Minimum confidence threshold
        type_aware: Whether to use type-aware matching
        auto_detect_join_keys: Whether to auto-detect join keys
        use_cache: Whether to use caching (default: True)
        instance_based: Whether to use instance-based matching (default: False)
        instance_sample_size: Sample size for instance-based matching

    Returns:
        Dictionary with match results
    """
    # Check user settings for cache_enabled
    from src.core.settings.settings_manager import get_preference

    cache_enabled = get_preference("system.cache_enabled", True)
    effective_use_cache = use_cache and cache_enabled

    if effective_use_cache:
        cache_key = generate_cache_key(
            catalog_a,
            schema_a,
            table_a,
            catalog_b,
            schema_b,
            table_b,
            threshold,
            type_aware,
        )
        # Include instance_based in cache key if enabled
        if instance_based:
            cache_key = f"{cache_key}_instance_{instance_sample_size}"

        if cache_key in _match_cache:
            logger.debug(
                f"Cache hit for match: {catalog_a}.{schema_a}.{table_a} ↔ {catalog_b}.{schema_b}.{table_b}"
            )
            return _match_cache[cache_key]

    # Perform matching
    result = match_tables(
        catalog_a,
        schema_a,
        table_a,
        catalog_b,
        schema_b,
        table_b,
        threshold,
        type_aware,
        auto_detect_join_keys,
        instance_based,
        instance_sample_size,
    )

    # Cache result if enabled
    if effective_use_cache:
        cache_key = generate_cache_key(
            catalog_a,
            schema_a,
            table_a,
            catalog_b,
            schema_b,
            table_b,
            threshold,
            type_aware,
        )
        # Include instance_based in cache key if enabled
        if instance_based:
            cache_key = f"{cache_key}_instance_{instance_sample_size}"
        _match_cache[cache_key] = result
        logger.debug(f"Cached match result: {cache_key}")

    return result


def batch_match_tables(
    source_tables: list[dict[str, str]],
    target_tables: list[dict[str, str]],
    threshold: float = 0.8,
    type_aware: bool = True,
    auto_detect_join_keys: bool = True,
    instance_based: bool = False,
    instance_sample_size: int = 1000,
) -> list[dict[str, Any]]:
    """
    Batch match multiple source tables against multiple target tables.

    Args:
        source_tables: List of source table definitions [{"catalog": "...", "schema": "...", "table": "..."}]
        target_tables: List of target table definitions [{"catalog": "...", "schema": "...", "table": "..."}]
        threshold: Minimum confidence threshold
        type_aware: Whether to use type-aware matching
        auto_detect_join_keys: Whether to auto-detect join keys
        instance_based: Whether to use instance-based matching (default: False)
        instance_sample_size: Sample size for instance-based matching

    Returns:
        List of match results
    """
    results = []

    for source in source_tables:
        for target in target_tables:
            try:
                match_result = match_tables_with_cache(
                    catalog_a=source["catalog"],
                    schema_a=source["schema"],
                    table_a=source["table"],
                    catalog_b=target["catalog"],
                    schema_b=target["schema"],
                    table_b=target["table"],
                    threshold=threshold,
                    type_aware=type_aware,
                    auto_detect_join_keys=auto_detect_join_keys,
                    use_cache=True,
                    instance_based=instance_based,
                    instance_sample_size=instance_sample_size,
                )
                results.append(match_result)
            except Exception as exc:
                logger.error(
                    f"Failed to match {source['catalog']}.{source['schema']}.{source['table']} "
                    f"↔ {target['catalog']}.{target['schema']}.{target['table']}: {exc}",
                )
                # Continue with other matches
                continue

    return results
