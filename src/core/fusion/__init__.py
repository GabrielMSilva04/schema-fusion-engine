"""Fusion engine modules for SchemaFusion."""

from src.core.fusion.fusion import (
    generate_fusion_from_matches,
    generate_view_sql,
    get_column_type_map,
    update_fusion_view,
    validate_sql,
)
from src.core.fusion.fusion_multi_source import (
    find_multi_source_join_keys,
    generate_multi_source_fusion,
    generate_multi_source_join_sql,
    generate_multi_source_union_sql,
    validate_multi_source_sources,
)
from src.core.fusion.star_schema import (
    create_star_schema,
    delete_star_schema,
    generate_star_schema_query,
    get_star_schema,
    list_star_schemas,
)

__all__ = [
    # Fusion
    "generate_fusion_from_matches",
    "generate_view_sql",
    "get_column_type_map",
    "update_fusion_view",
    "validate_sql",
    # Multi-source fusion
    "generate_multi_source_fusion",
    "generate_multi_source_join_sql",
    "generate_multi_source_union_sql",
    "validate_multi_source_sources",
    "find_multi_source_join_keys",
    # Star schema
    "create_star_schema",
    "generate_star_schema_query",
    "list_star_schemas",
    "get_star_schema",
    "delete_star_schema",
]

