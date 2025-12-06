# Troubleshooting Guide

Common issues and solutions for SchemaFusion Engine.

## Connection Issues

### Trino Connection Failed

**Symptoms:**
- `Failed to fetch catalogs: Connection refused`
- `Trino connection failed`

**Solutions:**
1. Verify Trino is running:
   ```bash
   docker compose ps
   curl http://localhost:8080/v1/info
   ```

2. Check Trino logs:
   ```bash
   docker compose logs trino
   ```

3. Verify network connectivity:
   ```bash
   telnet localhost 8080
   ```

4. Check environment variables:
   ```bash
   echo $TRINO_HOST
   echo $TRINO_PORT
   ```

### Data Source Connection Issues

**PostgreSQL:**
```bash
# Test connection
docker compose exec postgres psql -U postgres -d postgres -c "SELECT 1"

# Check Trino connector
docker compose logs trino | grep postgres
```

**MongoDB:**
```bash
# Test connection
docker compose exec mongo mongosh --eval "db.adminCommand('ping')"

# Check Trino connector
docker compose logs trino | grep mongo
```

## Query Execution Issues

### Query Timeout

**Symptoms:**
- Queries hang or timeout
- No response from API

**Solutions:**
1. Check Trino query status:
   ```sql
   SHOW QUERIES;
   ```

2. Increase timeout in Trino client configuration
3. Optimize query or add LIMIT clause
4. Check Trino worker resources

### Invalid Query Syntax

**Symptoms:**
- `Query execution failed: line X:Y: mismatched input`
- SQL syntax errors

**Solutions:**
1. Verify query syntax in Trino documentation
2. Check catalog/schema names are correct
3. Ensure table names are properly qualified: `catalog.schema.table`
4. Test query directly in Trino CLI first

### No Results Returned

**Symptoms:**
- Query succeeds but returns empty results
- `row_count: 0`

**Solutions:**
1. Verify data exists in source tables
2. Check catalog/schema/table names
3. Verify Trino can access the data source
4. Test with a simple query: `SELECT 1`

## Schema Matching Issues

### No Matches Found

**Symptoms:**
- `match_count: 0` even when columns seem similar

**Solutions:**
1. Lower the threshold (default 0.8):
   ```bash
   curl -X POST "http://localhost:8000/fusion/match" \
     -d '{"threshold": 0.6, ...}'
   ```

2. Check column names are actually similar
3. Verify both tables exist and are accessible
4. Check table info endpoint for column names

### Incorrect Matches

**Symptoms:**
- Matches have low confidence scores
- Wrong columns matched

**Solutions:**
1. Increase threshold to require higher confidence
2. Manually review and adjust matches
3. Use manual matching instead of automatic

## Fusion View Issues

### View Creation Fails

**Symptoms:**
- `Failed to create view: ...`
- SQL generation errors

**Solutions:**
1. Check matches are valid and complete
2. Verify join keys exist in both tables
3. Check Trino logs for SQL errors:
   ```bash
   docker compose logs trino | tail -50
   ```

4. Test SQL manually in Trino:
   ```sql
   -- Copy generated SQL and test
   ```

### View Not Found

**Symptoms:**
- `Failed to list views` or view doesn't appear

**Solutions:**
1. Verify catalog and schema:
   ```bash
   curl "http://localhost:8000/fusion/views?catalog=memory&schema=default"
   ```

2. Check view exists in Trino:
   ```sql
   SHOW TABLES FROM memory.default;
   ```

3. Views are stored in `memory.default` by default

## Performance Issues

### Slow Query Execution

**Symptoms:**
- High `execution_time_ms` values
- Queries take too long

**Solutions:**
1. Add indexes to source tables
2. Use `LIMIT` to restrict result size
3. Optimize Trino query execution
4. Check network latency to data sources
5. Monitor Trino worker resources

### High Memory Usage

**Symptoms:**
- API server uses excessive memory
- Out of memory errors

**Solutions:**
1. Reduce `max_rows` in query requests
2. Use pagination for large result sets
3. Monitor Trino memory usage
4. Adjust worker memory settings in Trino

## Logging Issues

### No Logs Appearing

**Symptoms:**
- No log output
- Missing request logs

**Solutions:**
1. Check log level:
   ```bash
   export LOG_LEVEL=DEBUG
   ```

2. Verify logging configuration
3. Check stdout/stderr redirection
4. For JSON format, verify log aggregation system

### Too Many Logs

**Symptoms:**
- Logs flooding output
- Performance degradation

**Solutions:**
1. Increase log level:
   ```bash
   export LOG_LEVEL=WARNING
   ```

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

1. **Check logs:**
   ```bash
   docker compose logs trino
   docker compose logs postgres
   docker compose logs mongo
   ```

2. **Verify connectivity:**
   ```bash
   python scripts/check_fusion.py
   python -m src.cli check
   ```

3. **Test components individually:**
   - Test Trino directly: `trino --server localhost:8080`
   - Test data sources independently
   - Test API endpoints with curl

4. **Review documentation:**
   - [Trino Documentation](https://trino.io/docs/)
   - [FastAPI Documentation](https://fastapi.tiangolo.com/)

