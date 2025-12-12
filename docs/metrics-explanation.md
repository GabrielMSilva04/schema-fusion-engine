# Understanding SchemaFusion Metrics

## Overview

The `/metrics` endpoint provides Prometheus-compatible metrics for monitoring the SchemaFusion Engine. This document explains what each metric means and how to interpret them.

## Metric Categories

### 1. SchemaFusion Custom Metrics

#### Query Metrics
- **`schemafusion_queries_total`** (counter)
  - Total number of SQL queries executed
  - Labels: `catalog`, `status` (success/error)
  - Example: `schemafusion_queries_total{catalog="postgres",status="success"} 42`

- **`schemafusion_query_duration_seconds`** (histogram)
  - Query execution time in seconds
  - Buckets: 0.1s, 0.5s, 1.0s, 2.5s, 5.0s, 10.0s
  - Use for: P50, P95, P99 latency calculations

- **`schemafusion_query_rows_returned`** (histogram)
  - Number of rows returned by queries
  - Helps identify large result sets

#### Cache Metrics
- **`schemafusion_cache_hits_total`** (counter)
  - Number of cache hits (queries served from cache)
  - Higher is better

- **`schemafusion_cache_misses_total`** (counter)
  - Number of cache misses (queries executed)
  - Calculate hit rate: `hits / (hits + misses) * 100`

- **`schemafusion_cache_size`** (gauge)
  - Current number of entries in cache
  - Label: `backend` (memory/redis)
  - Example: `schemafusion_cache_size{backend="redis"} 150`

#### Connection Pool Metrics
- **`schemafusion_connection_pool_size`** (gauge)
  - Maximum pool size configured
  - Example: `schemafusion_connection_pool_size 5`

- **`schemafusion_connection_pool_available`** (gauge)
  - Available connections in pool
  - Monitor for pool exhaustion

- **`schemafusion_connection_pool_created_total`** (counter)
  - Total connections created over time
  - High values indicate connection churn

#### Schema Matching Metrics
- **`schemafusion_schema_matches_total`** (counter)
  - Total schema matching operations performed

- **`schemafusion_schema_match_duration_seconds`** (histogram)
  - Time taken for schema matching
  - Buckets: 0.1s, 0.5s, 1.0s, 2.5s, 5.0s, 10.0s

#### Fusion View Metrics
- **`schemafusion_fusion_views_created_total`** (counter)
  - Total fusion views created

- **`schemafusion_fusion_views_deleted_total`** (counter)
  - Total fusion views deleted

- **`schemafusion_fusion_view_operations_total`** (counter)
  - Total operations on fusion views (create/update/delete)

#### Rate Limiting Metrics
- **`schemafusion_rate_limit_hits_total`** (counter)
  - Number of requests blocked by rate limiting
  - High values indicate need to adjust limits or investigate abuse

#### Error Metrics
- **`schemafusion_errors_total`** (counter)
  - Total number of errors encountered
  - Labels: `type` (query_error, connection_error, etc.)

#### Request Metrics
- **`schemafusion_requests_total`** (counter)
  - Total HTTP requests processed
  - Labels: `method`, `endpoint`, `status`

- **`schemafusion_request_duration_seconds`** (histogram)
  - HTTP request processing time
  - Includes all middleware overhead

### 2. HTTP Metrics (from Prometheus FastAPI Instrumentator)

#### Request Counts
- **`http_requests_total`** (counter)
  - Total requests by handler, method, and status
  - Example: `http_requests_total{handler="/health",method="GET",status="2xx"} 96`
  - Status codes: 2xx, 4xx, 5xx

#### Request Duration
- **`http_request_duration_seconds`** (histogram)
  - Request latency by handler
  - Buckets: 0.1s, 0.5s, 1.0s, +Inf
  - Use for: P95, P99 latency

- **`http_request_duration_highr_seconds`** (histogram)
  - Higher resolution latency (more buckets)
  - Buckets: 0.01s to 60s
  - Better for accurate percentile calculations

#### Request/Response Sizes
- **`http_request_size_bytes`** (summary)
  - Incoming request body sizes
  - Helps detect large payloads

- **`http_response_size_bytes`** (summary)
  - Outgoing response sizes
  - Monitor for large responses

### 3. Process Metrics (from Prometheus Client)

#### Memory
- **`process_virtual_memory_bytes`** (gauge)
  - Virtual memory usage
  - Example: `process_virtual_memory_bytes 2.8e+08` (280 MB)

- **`process_resident_memory_bytes`** (gauge)
  - Resident (physical) memory usage
  - Example: `process_resident_memory_bytes 8.4e+07` (84 MB)

#### CPU
- **`process_cpu_seconds_total`** (counter)
  - Total CPU time used
  - Calculate CPU %: `rate(process_cpu_seconds_total[5m]) * 100`

#### File Descriptors
- **`process_open_fds`** (gauge)
  - Currently open file descriptors
  - Monitor for leaks

- **`process_max_fds`** (gauge)
  - Maximum file descriptors allowed

#### Garbage Collection
- **`python_gc_objects_collected_total`** (counter)
  - Objects collected by GC
  - Labels: `generation` (0, 1, 2)

- **`python_gc_collections_total`** (counter)
  - Number of GC runs
  - High values may indicate memory pressure

## Interpreting Your Current Metrics

From your output:

### Healthy Indicators ✅
- **96 health checks** - Service is being monitored
- **Redis connected** - Cache backend is operational
- **Connection pool**: 1 available out of 5 - Good capacity
- **Cache size**: 0 entries - Normal for fresh start
- **Average latency**: ~13ms for health checks - Excellent performance

### Areas to Monitor ⚠️
- **3 failed auth attempts** (4xx on `/fusion/catalogs`, `/fusion/cache/stats`, `/fusion/views`)
  - Expected if API key not configured correctly
  - Fix: Set proper API key or disable authentication for testing

- **PostgreSQL/MongoDB drivers not installed**
  - Expected if using optional health checks
  - Not critical unless you need direct DB connections

## Useful Prometheus Queries

### Cache Hit Rate
```promql
rate(schemafusion_cache_hits_total[5m]) / 
(rate(schemafusion_cache_hits_total[5m]) + rate(schemafusion_cache_misses_total[5m])) * 100
```

### Error Rate
```promql
rate(schemafusion_errors_total[5m])
```

### P95 Query Latency
```promql
histogram_quantile(0.95, rate(schemafusion_query_duration_seconds_bucket[5m]))
```

### Request Rate by Endpoint
```promql
rate(http_requests_total[5m]) by (handler)
```

### Memory Usage Percentage
```promql
(process_resident_memory_bytes / process_max_fds) * 100
```

### Connection Pool Utilization
```promql
(1 - (schemafusion_connection_pool_available / schemafusion_connection_pool_size)) * 100
```

## Setting Up Monitoring

1. **Configure Prometheus** to scrape `/metrics` endpoint
2. **Import Grafana dashboard** from `monitoring/grafana-dashboard.json`
3. **Set up alerts** using `monitoring/alertmanager-rules.yml`

See `docs/monitoring-setup.md` for detailed instructions.

## Best Practices

1. **Monitor cache hit rate** - Should be >70% for good performance
2. **Watch error rates** - Investigate spikes immediately
3. **Track query latency** - P95 should be <1s for most queries
4. **Monitor connection pool** - Available connections should be >20% of pool size
5. **Set up alerts** - Use the provided AlertManager rules

## Troubleshooting

### High Error Rate
- Check logs: `docker logs schemafusion-api`
- Review error types in `schemafusion_errors_total`
- Check dependency health: `curl http://localhost:8000/health/detailed`

### Low Cache Hit Rate
- Review cache TTL settings
- Check if queries are cacheable (SELECT queries only)
- Monitor cache size for eviction

### High Latency
- Check query complexity
- Review connection pool utilization
- Monitor Trino performance
- Check for rate limiting

### Memory Growth
- Monitor `process_resident_memory_bytes`
- Check for memory leaks in logs
- Review cache size limits





