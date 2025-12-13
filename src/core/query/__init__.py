"""Query execution and validation modules for SchemaFusion."""

from src.core.query.query_cache import QueryCache, create_cache_backend
from src.core.query.query_executor import QueryExecutor, QueryResult, query_executor
from src.core.query.query_validation import (
    QueryValidationError,
    analyze_query_complexity,
    validate_query,
    validate_sql,
)
from src.core.query.redis_cache import RedisQueryCache
from src.core.query.trino_client import TrinoClient, trino_client

# Alias for backward compatibility
get_query_cache_backend = create_cache_backend

__all__ = [
    "TrinoClient",
    "trino_client",
    "validate_query",
    "validate_sql",
    "analyze_query_complexity",
    "QueryValidationError",
    "QueryCache",
    "get_query_cache_backend",
    "create_cache_backend",
    "RedisQueryCache",
    "QueryExecutor",
    "QueryResult",
    "query_executor",
]
