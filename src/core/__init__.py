"""Core business logic for SchemaFusion engine.

This package provides backward compatibility imports for all core modules.
"""

# Fusion - core fusion functions
from src.core.fusion.fusion import (
    generate_fusion_from_matches,
    generate_view_sql,
    get_column_type_map,
    update_fusion_view,
    validate_sql,
)

# Fusion - multi-source functions
from src.core.fusion.fusion_multi_source import (
    find_multi_source_join_keys,
    generate_multi_source_fusion,
    generate_multi_source_join_sql,
    generate_multi_source_union_sql,
    validate_multi_source_sources,
)

# Fusion - star schema functions
from src.core.fusion.star_schema import (
    create_star_schema,
    delete_star_schema,
    generate_star_schema_query,
    get_star_schema,
    list_star_schemas,
)

# Infrastructure
from src.core.infrastructure import (
    Base,
    DataFragment,
    GlobalEntity,
    SchemaMatch,
    Settings,
    TrinoConnectionPool,
    get_engine,
    get_session,
    init_db,
    settings,
)

# Matching
from src.core.matching.matching import (
    batch_match_tables,
    detect_join_keys,
    fetch_columns,
    fetch_columns_with_types,
    find_matches,
    match_tables,
    match_tables_with_cache,
)

# Middleware
from src.core.middleware.auth import APIKeyDep, verify_api_key
from src.core.middleware.middleware import RequestIDMiddleware
from src.core.middleware.rate_limit import RateLimitMiddleware
from src.core.middleware.request_limit import RequestSizeLimitMiddleware

# Monitoring
from src.core.monitoring import (
    cache_hits_total,
    cache_misses_total,
    cache_size,
    check_all,
    check_mongodb,
    check_postgres,
    check_redis,
    check_trino,
    connection_pool_available,
    connection_pool_created_total,
    connection_pool_size,
    errors_total,
    fusion_view_operations_total,
    fusion_views_created_total,
    fusion_views_deleted_total,
    query_duration_seconds,
    query_executions_total,
    query_rows_returned,
    rate_limit_hits_total,
    request_duration_seconds,
    requests_total,
    schema_match_duration_seconds,
    schema_matches_total,
    setup_logging,
)

# Query
from src.core.query import (
    QueryCache,
    QueryValidationError,
    RedisQueryCache,
    TrinoClient,
    analyze_query_complexity,
    get_query_cache_backend,
    trino_client,
    validate_query,
)

__all__ = [
    # Fusion
    "generate_fusion_from_matches",
    "generate_view_sql",
    "get_column_type_map",
    "update_fusion_view",
    "validate_sql",
    "generate_multi_source_fusion",
    "generate_multi_source_join_sql",
    "generate_multi_source_union_sql",
    "validate_multi_source_sources",
    "find_multi_source_join_keys",
    "create_star_schema",
    "generate_star_schema_query",
    "list_star_schemas",
    "get_star_schema",
    "delete_star_schema",
    # Matching
    "match_tables",
    "match_tables_with_cache",
    "batch_match_tables",
    "find_matches",
    "detect_join_keys",
    "fetch_columns",
    "fetch_columns_with_types",
    # Query
    "TrinoClient",
    "trino_client",
    "validate_query",
    "analyze_query_complexity",
    "QueryValidationError",
    "QueryCache",
    "get_query_cache_backend",
    "RedisQueryCache",
    # Infrastructure
    "Settings",
    "settings",
    "TrinoConnectionPool",
    "Base",
    "GlobalEntity",
    "DataFragment",
    "SchemaMatch",
    "get_engine",
    "get_session",
    "init_db",
    # Middleware
    "RequestIDMiddleware",
    "RateLimitMiddleware",
    "RequestSizeLimitMiddleware",
    "verify_api_key",
    "APIKeyDep",
    # Monitoring
    "setup_logging",
    "check_trino",
    "check_postgres",
    "check_mongodb",
    "check_redis",
    "check_all",
    "query_executions_total",
    "query_duration_seconds",
    "query_rows_returned",
    "errors_total",
    "cache_hits_total",
    "cache_misses_total",
    "cache_size",
    "connection_pool_size",
    "connection_pool_available",
    "connection_pool_created_total",
    "schema_matches_total",
    "schema_match_duration_seconds",
    "fusion_views_created_total",
    "fusion_views_deleted_total",
    "fusion_view_operations_total",
    "rate_limit_hits_total",
    "requests_total",
    "request_duration_seconds",
]
