"""Schema matching modules for SchemaFusion."""

from src.core.matching.matching import (
    batch_match_tables,
    detect_join_keys,
    fetch_columns,
    fetch_columns_with_types,
    find_matches,
    match_tables,
    match_tables_with_cache,
)

__all__ = [
    "match_tables",
    "match_tables_with_cache",
    "batch_match_tables",
    "find_matches",
    "detect_join_keys",
    "fetch_columns",
    "fetch_columns_with_types",
]

