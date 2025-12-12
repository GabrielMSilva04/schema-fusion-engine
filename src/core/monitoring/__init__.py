"""Monitoring and observability modules for SchemaFusion."""

from src.core.monitoring.health_check import check_all, check_mongodb, check_postgres, check_redis, check_trino
from src.core.monitoring.logging_config import setup_logging
from src.core.monitoring.metrics import (
    cache_hits_total,
    cache_misses_total,
    cache_size,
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
)

__all__ = [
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

