"""Custom Prometheus metrics for SchemaFusion."""

from prometheus_client import Counter, Gauge, Histogram

# Query metrics
query_executions_total = Counter(
    "schemafusion_queries_total",
    "Total number of queries executed",
    ["status", "catalog"],
)

query_duration_seconds = Histogram(
    "schemafusion_query_duration_seconds",
    "Query execution duration in seconds",
    ["catalog"],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0),
)

query_rows_returned = Histogram(
    "schemafusion_query_rows_returned",
    "Number of rows returned by queries",
    ["catalog"],
    buckets=(10, 100, 500, 1000, 5000, 10000, 50000, 100000),
)

# Cache metrics
cache_hits_total = Counter(
    "schemafusion_cache_hits_total",
    "Total number of cache hits",
    ["backend"],
)

cache_misses_total = Counter(
    "schemafusion_cache_misses_total",
    "Total number of cache misses",
    ["backend"],
)

cache_size = Gauge(
    "schemafusion_cache_size",
    "Current cache size (number of entries)",
    ["backend"],
)

# Connection pool metrics
connection_pool_size = Gauge(
    "schemafusion_connection_pool_size",
    "Connection pool size",
)

connection_pool_available = Gauge(
    "schemafusion_connection_pool_available",
    "Available connections in pool",
)

connection_pool_created_total = Counter(
    "schemafusion_connection_pool_created_total",
    "Total number of connections created",
)

# Schema matching metrics
schema_matches_total = Counter(
    "schemafusion_schema_matches_total",
    "Total number of schema matches performed",
    ["status"],
)

schema_match_duration_seconds = Histogram(
    "schemafusion_schema_match_duration_seconds",
    "Schema matching duration in seconds",
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# Fusion view metrics
fusion_views_created_total = Counter(
    "schemafusion_fusion_views_created_total",
    "Total number of fusion views created",
)

fusion_views_deleted_total = Counter(
    "schemafusion_fusion_views_deleted_total",
    "Total number of fusion views deleted",
)

fusion_view_operations_total = Counter(
    "schemafusion_fusion_view_operations_total",
    "Total number of fusion view operations",
    ["operation"],
)

# Rate limiting metrics
rate_limit_hits_total = Counter(
    "schemafusion_rate_limit_hits_total",
    "Total number of rate limit hits",
    ["ip"],
)

# Error metrics
errors_total = Counter(
    "schemafusion_errors_total",
    "Total number of errors",
    ["type", "endpoint"],
)

# Request metrics
requests_total = Counter(
    "schemafusion_requests_total",
    "Total number of requests",
    ["method", "endpoint", "status"],
)

request_duration_seconds = Histogram(
    "schemafusion_request_duration_seconds",
    "Request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0),
)

