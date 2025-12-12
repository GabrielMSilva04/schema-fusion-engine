"""Type conversion utilities for SchemaFusion Engine."""

import re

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


def get_common_type(type_a: str, type_b: str, type_coercion_map: dict[str, str]) -> str:
    """
    Determine common type for two Trino types (for UNION ALL coercion).

    Args:
        type_a: First type string
        type_b: Second type string
        type_coercion_map: Type coercion mapping dictionary

    Returns:
        Common type that both types can be coerced to
    """
    normalized_a = normalize_trino_type(type_a)
    normalized_b = normalize_trino_type(type_b)

    # If types are the same, return as-is
    if normalized_a == normalized_b:
        return type_coercion_map.get(normalized_a, "VARCHAR")

    # Get coercion targets
    coerced_a = type_coercion_map.get(normalized_a, "VARCHAR")
    coerced_b = type_coercion_map.get(normalized_b, "VARCHAR")

    # If both coerce to the same type, use that
    if coerced_a == coerced_b:
        return coerced_a

    # Priority: VARCHAR > DOUBLE > TIMESTAMP > BOOLEAN > JSON
    priority = ["VARCHAR", "DOUBLE", "TIMESTAMP", "BOOLEAN", "JSON"]
    for ptype in priority:
        if coerced_a == ptype or coerced_b == ptype:
            return ptype

    # Default to VARCHAR
    return "VARCHAR"
