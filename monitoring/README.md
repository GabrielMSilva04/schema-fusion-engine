# Monitoring Configuration

This directory contains monitoring configuration files for SchemaFusion Engine.

## Files

- **grafana-dashboard.json**: Grafana dashboard configuration with panels for:
  - Query execution rate and duration
  - Cache hit rate and size
  - Error rates
  - Connection pool status
  - Request metrics

- **alertmanager-rules.yml**: Prometheus AlertManager rules for:
  - High error rates
  - Query failures
  - Slow queries
  - Low cache hit rate
  - Connection pool exhaustion
  - Service availability

## Setup

### Grafana Dashboard

1. Import the dashboard:
   ```bash
   # Copy grafana-dashboard.json to Grafana
   # Or import via Grafana UI: Configuration > Data Sources > Import Dashboard
   ```

2. Configure Prometheus data source in Grafana:
   - URL: `http://prometheus:9090` (or your Prometheus endpoint)
   - Access: Server (default)

3. Import dashboard JSON:
   - Go to Dashboards > Import
   - Upload `grafana-dashboard.json`
   - Select Prometheus data source

### AlertManager Rules

1. Copy rules to Prometheus:
   ```bash
   # In your Prometheus configuration (prometheus.yml):
   rule_files:
     - "/path/to/alertmanager-rules.yml"
   ```

2. Configure AlertManager:
   ```yaml
   # alertmanager.yml
   route:
     receiver: 'default'
     routes:
       - match:
           severity: critical
         receiver: 'critical-alerts'
   ```

3. Restart Prometheus and AlertManager

## Custom Metrics

SchemaFusion exposes the following custom Prometheus metrics:

### Query Metrics
- `schemafusion_queries_total`: Total queries executed (by status, catalog)
- `schemafusion_query_duration_seconds`: Query execution duration histogram
- `schemafusion_query_rows_returned`: Number of rows returned histogram

### Cache Metrics
- `schemafusion_cache_hits_total`: Cache hits (by backend)
- `schemafusion_cache_misses_total`: Cache misses (by backend)
- `schemafusion_cache_size`: Current cache size (by backend)

### Connection Pool Metrics
- `schemafusion_connection_pool_size`: Pool size
- `schemafusion_connection_pool_available`: Available connections
- `schemafusion_connection_pool_created_total`: Total connections created

### Error Metrics
- `schemafusion_errors_total`: Total errors (by type, endpoint)
- `schemafusion_requests_total`: Total requests (by method, endpoint, status)
- `schemafusion_request_duration_seconds`: Request duration histogram

## Accessing Metrics

Metrics are exposed at: `http://localhost:8000/metrics`

Example query:
```bash
curl http://localhost:8000/metrics | grep schemafusion
```

## Alert Thresholds

Default alert thresholds (configurable in `alertmanager-rules.yml`):

- **High Error Rate**: > 10 errors/sec for 5 minutes
- **Query Failure Rate**: > 10% failures for 5 minutes
- **Slow Queries**: p95 > 30 seconds for 5 minutes
- **Low Cache Hit Rate**: < 50% for 10 minutes
- **Connection Pool**: < 10% available for 5 minutes
- **Request Latency**: p95 > 2 seconds for 5 minutes

Adjust thresholds based on your production requirements.






