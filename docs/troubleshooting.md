# Troubleshooting Guide

Common issues and solutions for SchemaFusion Engine.

## Connection Issues

### Trino Connection Failed

**Symptoms:** `Failed to fetch catalogs: Connection refused` or `Trino connection failed`

**Solutions:**
1. Verify Trino is running: `docker compose ps` and `curl http://localhost:8080/v1/info`
2. Check Trino logs: `docker compose logs trino`
3. Verify network connectivity: `telnet localhost 8080`
4. Check environment variables: `echo $TRINO_HOST $TRINO_PORT`

### Data Source Connection Issues

**PostgreSQL:** `docker compose exec postgres psql -U postgres -d postgres -c "SELECT 1"`
**MongoDB:** `docker compose exec mongo mongosh --eval "db.adminCommand('ping')"`
**Check Trino logs:** `docker compose logs trino | grep -E "postgres|mongo|kafka"`

## Query Execution Issues

### Query Timeout

**Symptoms:** Queries hang or timeout, no response from API

**Solutions:**
1. Check Trino query status: `SHOW QUERIES;` in Trino CLI
2. Increase timeout: Set `QUERY_TIMEOUT_SECONDS` in `.env` (default: 300s)
3. Optimize query or add LIMIT clause
4. Check Trino worker resources

### Invalid Query Syntax

**Symptoms:** `Query execution failed: line X:Y: mismatched input` or SQL syntax errors

**Solutions:**
1. Verify query syntax in [Trino documentation](https://trino.io/docs/)
2. Check catalog/schema names: Use `SHOW CATALOGS` and `SHOW SCHEMAS FROM catalog`
3. Ensure table names are qualified: `catalog.schema.table`
4. Test query directly in Trino CLI: `docker compose exec trino trino --execute "YOUR_QUERY"`

### No Results Returned

**Symptoms:** Query succeeds but returns empty results (`row_count: 0`)

**Solutions:**
1. Verify data exists: Query source tables directly via Trino
2. Check catalog/schema/table names are correct
3. Verify Trino connector can access the data source
4. Test with simple query: `SELECT 1`

## Schema Matching Issues

### No Matches Found

**Symptoms:** `match_count: 0` even when columns seem similar

**Solutions:**
1. Lower the threshold (default 0.8): Set `"threshold": 0.6` in match request
2. Check column names are actually similar (use table info endpoint)
3. Verify both tables exist and are accessible
4. Review column names: `GET /fusion/catalogs/{catalog}/schemas/{schema}/tables/{table}`

### Incorrect Matches

**Symptoms:** Matches have low confidence scores or wrong columns matched

**Solutions:**
1. Increase threshold to require higher confidence (e.g., `0.9`)
2. Manually review and adjust matches via API
3. Use manual matching instead of automatic matching

## Fusion View Issues

### View Creation Fails

**Symptoms:** `Failed to create view: ...` or SQL generation errors

**Solutions:**
1. Check matches are valid and complete
2. Verify join keys exist in both tables
3. Check Trino logs: `docker compose logs trino | tail -50`
4. Test SQL manually in Trino CLI
5. For multi-source fusion, ensure all sources are valid and accessible

### View Not Found

**Symptoms:** `Failed to list views` or view doesn't appear

**Solutions:**
1. Verify catalog and schema: `GET /fusion/views?catalog=memory&schema=default`
2. Check view exists in Trino: `SHOW TABLES FROM memory.default;`
3. Views are stored in `memory.default` by default (configurable via `VIEW_CATALOG` and `VIEW_SCHEMA`)

## Performance Issues

### Slow Query Execution

**Symptoms:** High `execution_time_ms` values, queries take too long

**Solutions:**
1. Add indexes to source tables (especially join keys)
2. Use `LIMIT` to restrict result size
3. Optimize Trino query execution (check query plan)
4. Check network latency to data sources
5. Monitor Trino worker resources
6. For multi-source JOINs, consider UNION ALL if appropriate

### High Memory Usage

**Symptoms:** API server uses excessive memory, out of memory errors

**Solutions:**
1. Reduce `max_rows` in query requests (default: 1000, max: 10000)
2. Use pagination for large result sets
3. Monitor Trino memory usage
4. Adjust worker memory settings in Trino configuration
5. Enable query result caching to reduce repeated queries

## Logging Issues

### No Logs Appearing

**Symptoms:** No log output, missing request logs

**Solutions:**
1. Check log level: Set `LOG_LEVEL=DEBUG` in `.env`
2. Verify logging configuration
3. Check stdout/stderr redirection
4. For JSON format, verify log aggregation system

### Too Many Logs

**Symptoms:** Logs flooding output, performance degradation

**Solutions:**
1. Increase log level: Set `LOG_LEVEL=WARNING` or `LOG_LEVEL=ERROR` in `.env`
2. Filter logs in log aggregation system
3. Disable debug logging in production

## Common Error Messages

### "Table not found"

- Verify catalog/schema/table names
- Check Trino connector configuration
- Ensure table exists in data source

### "Catalog does not exist"

- Verify catalog name in Trino
- Check `SHOW CATALOGS` output
- Review Trino connector configuration files

### "Permission denied"

- Check Trino user permissions
- Verify data source access credentials
- Review Trino connector security settings

## Getting Help

1. **Check logs:** `docker compose logs trino postgres mongo`
2. **Verify connectivity:** `python scripts/check_fusion.py` or `python -m src.cli check`
3. **Test components:** Trino CLI, data sources independently, API endpoints
4. **Review documentation:** [Trino Docs](https://trino.io/docs/), [FastAPI Docs](https://fastapi.tiangolo.com/)
