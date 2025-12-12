# Monitoring Setup Guide

This guide explains how to set up monitoring for SchemaFusion Engine using Prometheus, Grafana, and AlertManager.

## Overview

SchemaFusion Engine exposes metrics in Prometheus format and provides:
- Custom application metrics
- Grafana dashboard templates
- AlertManager alert rules

## Architecture

```
SchemaFusion API (Port 8000)
    ↓
/metrics endpoint (Prometheus format)
    ↓
Prometheus (Scrapes metrics)
    ↓
    ├─→ Grafana (Visualization)
    └─→ AlertManager (Alerting)
```

## Prerequisites

- Prometheus installed and running
- Grafana installed and running (optional, for visualization)
- AlertManager installed and running (optional, for alerting)
- Network access to SchemaFusion API

## Step 1: Configure Prometheus

### 1.1 Add SchemaFusion to Prometheus Configuration

Edit `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'schemafusion'
    scrape_interval: 15s
    metrics_path: '/metrics'
    static_configs:
      - targets: ['localhost:8000']  # SchemaFusion API endpoint
        labels:
          service: 'schemafusion-api'
          environment: 'production'
```

### 1.2 Reload Prometheus

```bash
# If using systemd
sudo systemctl reload prometheus

# Or restart
sudo systemctl restart prometheus
```

### 1.3 Verify Metrics Collection

Check Prometheus targets:
```
http://localhost:9090/targets
```

Verify SchemaFusion metrics are available:
```
http://localhost:9090/graph?g0.expr=schemafusion_queries_total
```

## Step 2: Import Grafana Dashboard

### 2.1 Configure Prometheus Data Source

1. Open Grafana: `http://localhost:3000`
2. Go to **Configuration** → **Data Sources**
3. Click **Add data source**
4. Select **Prometheus**
5. Configure:
   - **URL**: `http://prometheus:9090` (or your Prometheus endpoint)
   - **Access**: Server (default)
6. Click **Save & Test**

### 2.2 Import Dashboard

1. Go to **Dashboards** → **Import**
2. Upload `monitoring/grafana-dashboard.json`
   - Or paste the JSON content
3. Select **Prometheus** data source
4. Click **Import**

### 2.3 Dashboard Panels

The dashboard includes:

- **Query Execution Rate**: Queries per second by status
- **Query Duration (p95)**: 95th percentile query duration
- **Cache Hit Rate**: Percentage of cache hits
- **Cache Size**: Number of cached entries
- **Query Rows Returned**: Distribution of rows per query
- **Error Rate**: Errors per second by type
- **Connection Pool Status**: Available connections percentage
- **Total Queries**: Cumulative query count
- **Request Rate**: Requests per second by method and endpoint

## Step 3: Configure AlertManager

### 3.1 Add Alert Rules to Prometheus

Edit `prometheus.yml`:

```yaml
rule_files:
  - '/path/to/monitoring/alertmanager-rules.yml'
```

Or copy rules to Prometheus rules directory:
```bash
cp monitoring/alertmanager-rules.yml /etc/prometheus/rules/schemafusion.yml
```

### 3.2 Configure AlertManager

Edit `alertmanager.yml`:

```yaml
route:
  receiver: 'default'
  routes:
    - match:
        severity: critical
      receiver: 'critical-alerts'
      continue: true
    - match:
        severity: warning
      receiver: 'warning-alerts'

receivers:
  - name: 'default'
    webhook_configs:
      - url: 'http://your-webhook-url'
  
  - name: 'critical-alerts'
    email_configs:
      - to: 'ops-team@example.com'
        from: 'alerts@example.com'
        smarthost: 'smtp.example.com:587'
        auth_username: 'alerts@example.com'
        auth_password: 'password'
  
  - name: 'warning-alerts'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
        channel: '#alerts'
```

### 3.3 Reload AlertManager

```bash
sudo systemctl reload alertmanager
```

## Step 4: Verify Monitoring

### 4.1 Check Metrics Endpoint

```bash
curl http://localhost:8000/metrics | grep schemafusion
```

You should see metrics like:
```
schemafusion_queries_total{status="success",catalog="postgres"} 150.0
schemafusion_query_duration_seconds_bucket{le="0.1",catalog="postgres"} 120.0
schemafusion_cache_hits_total{backend="redis"} 45.0
```

### 4.2 Test Alerts

Trigger a test alert:
```bash
# Simulate high error rate (if possible)
# Or manually create alert in Prometheus
```

### 4.3 Verify Dashboard

1. Open Grafana dashboard
2. Verify panels show data
3. Check time ranges
4. Verify metrics are updating

## Available Metrics

### Query Metrics

- `schemafusion_queries_total`: Total queries executed
  - Labels: `status` (success/error), `catalog`
- `schemafusion_query_duration_seconds`: Query execution duration (histogram)
  - Labels: `catalog`
- `schemafusion_query_rows_returned`: Rows returned per query (histogram)
  - Labels: `catalog`

### Cache Metrics

- `schemafusion_cache_hits_total`: Cache hits
  - Labels: `backend` (memory/redis)
- `schemafusion_cache_misses_total`: Cache misses
  - Labels: `backend` (memory/redis)
- `schemafusion_cache_size`: Current cache size
  - Labels: `backend` (memory/redis)

### Connection Pool Metrics

- `schemafusion_connection_pool_size`: Pool size
- `schemafusion_connection_pool_available`: Available connections
- `schemafusion_connection_pool_created_total`: Total connections created

### Error Metrics

- `schemafusion_errors_total`: Total errors
  - Labels: `type`, `endpoint`
- `schemafusion_requests_total`: Total requests
  - Labels: `method`, `endpoint`, `status`
- `schemafusion_request_duration_seconds`: Request duration (histogram)
  - Labels: `method`, `endpoint`

## Alert Rules

Default alert rules (configurable in `monitoring/alertmanager-rules.yml`):

### Critical Alerts

- **HighQueryFailureRate**: > 10% query failures for 5 minutes
- **ConnectionPoolExhausted**: < 10% connections available for 5 minutes
- **ServiceDown**: Service unavailable for 1 minute

### Warning Alerts

- **HighErrorRate**: > 10 errors/sec for 5 minutes
- **SlowQueries**: p95 query duration > 30 seconds for 5 minutes
- **LowCacheHitRate**: < 50% cache hit rate for 10 minutes
- **HighRequestLatency**: p95 request latency > 2 seconds for 5 minutes
- **HighMemoryUsage**: Memory usage > 1.5GB for 5 minutes

## Customization

### Adjust Alert Thresholds

Edit `monitoring/alertmanager-rules.yml`:

```yaml
- alert: SlowQueries
  expr: histogram_quantile(0.95, rate(schemafusion_query_duration_seconds_bucket[5m])) > 60  # Changed from 30
  for: 10m  # Changed from 5m
```

### Add Custom Metrics

1. Add metric in `src/core/metrics.py`:
```python
custom_metric = Counter(
    "schemafusion_custom_total",
    "Custom metric description",
    ["label1", "label2"],
)
```

2. Use in code:
```python
from src.core.metrics import custom_metric
custom_metric.labels(label1="value1", label2="value2").inc()
```

3. Add to Grafana dashboard if needed

### Custom Dashboard Panels

1. Open Grafana dashboard
2. Click **Edit**
3. Add new panel
4. Use Prometheus queries:
   ```
   rate(schemafusion_queries_total[5m])
   ```

## Docker Compose Setup

For local development with monitoring:

```yaml
services:
  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - ./monitoring/alertmanager-rules.yml:/etc/prometheus/rules/schemafusion.yml
    ports:
      - "9090:9090"
  
  grafana:
    image: grafana/grafana:latest
    volumes:
      - grafana-data:/var/lib/grafana
      - ./monitoring/grafana-dashboard.json:/etc/grafana/provisioning/dashboards/schemafusion.json
    ports:
      - "3000:3000"
  
  alertmanager:
    image: prom/alertmanager:latest
    volumes:
      - ./alertmanager.yml:/etc/alertmanager/alertmanager.yml
    ports:
      - "9093:9093"
```

## Troubleshooting

### No Metrics Appearing

1. **Check API is running**:
   ```bash
   curl http://localhost:8000/health
   ```

2. **Check metrics endpoint**:
   ```bash
   curl http://localhost:8000/metrics
   ```

3. **Check Prometheus targets**:
   ```
   http://localhost:9090/targets
   ```

4. **Check Prometheus logs**:
   ```bash
   journalctl -u prometheus -f
   ```

### Dashboard Shows No Data

1. **Verify data source**:
   - Check Prometheus URL in Grafana
   - Test data source connection

2. **Check time range**:
   - Ensure time range includes when metrics were collected
   - Try "Last 5 minutes"

3. **Verify metric names**:
   - Check Prometheus for available metrics
   - Ensure metric names match dashboard queries

### Alerts Not Firing

1. **Check AlertManager status**:
   ```
   http://localhost:9093/#/alerts
   ```

2. **Check Prometheus rules**:
   ```
   http://localhost:9090/rules
   ```

3. **Test alert expression**:
   ```
   http://localhost:9090/graph?g0.expr=<alert-expression>
   ```

4. **Check AlertManager configuration**:
   - Verify receivers are configured
   - Check notification channels

## Best Practices

1. **Set appropriate scrape intervals**:
   - 15s for production
   - 30s for development

2. **Configure retention**:
   - Keep metrics for 15-30 days
   - Use remote storage for longer retention

3. **Monitor alert fatigue**:
   - Adjust thresholds to reduce false positives
   - Group related alerts

4. **Regular dashboard reviews**:
   - Review dashboards weekly
   - Adjust panels based on usage

5. **Document custom metrics**:
   - Document any custom metrics added
   - Update this guide with new metrics

## Related Documentation

- [Monitoring README](../monitoring/README.md) - Quick reference
- [AlertManager Rules](../monitoring/alertmanager-rules.yml) - Alert definitions
- [Grafana Dashboard](../monitoring/grafana-dashboard.json) - Dashboard configuration
- [Prometheus Documentation](https://prometheus.io/docs/) - Prometheus guides






