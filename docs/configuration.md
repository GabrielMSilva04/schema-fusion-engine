# Configuration Guide

SchemaFusion Engine configuration options and environment variables.

## Environment Variables

SchemaFusion uses Pydantic Settings for configuration management. All settings can be configured via environment variables or a `.env` file.

### Trino Configuration

| Variable | Default | Description |
|---------|---------|-------------|
| `TRINO_HOST` | `localhost` | Trino coordinator hostname |
| `TRINO_PORT` | `8080` | Trino coordinator port |
| `TRINO_USER` | `schemafusion` | Trino user for authentication |

**Example:**
```bash
export TRINO_HOST=trino.example.com
export TRINO_PORT=8080
export TRINO_USER=myuser
```

### FastAPI Configuration

| Variable | Default | Description |
|---------|---------|-------------|
| `API_HOST` | `0.0.0.0` | API server bind address |
| `API_PORT` | `8000` | API server port |
| `API_RELOAD` | `True` | Enable auto-reload (development) |

**Example:**
```bash
export API_HOST=0.0.0.0
export API_PORT=8000
export API_RELOAD=false  # Set to false in production
```

### Logging Configuration

| Variable | Default | Description |
|---------|---------|-------------|
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) |
| `LOG_FORMAT` | `text` | Log format (`text` or `json`) |

**Example:**
```bash
export LOG_LEVEL=INFO
export LOG_FORMAT=json  # Use JSON for log aggregation
```

### View Catalog Configuration

| Variable | Default | Description |
|---------|---------|-------------|
| `VIEW_CATALOG` | `memory` | Catalog for storing fusion views |
| `VIEW_SCHEMA` | `default` | Schema for storing fusion views |

**Example:**
```bash
export VIEW_CATALOG=memory
export VIEW_SCHEMA=default
```

### Query Configuration

| Variable | Default | Description |
|---------|---------|-------------|
| `QUERY_TIMEOUT_SECONDS` | `300` | Maximum query execution time in seconds (5 minutes) |
| `QUERY_TIMEOUT_ENABLED` | `True` | Enable query timeout enforcement |

**Example:**
```bash
export QUERY_TIMEOUT_SECONDS=600  # 10 minutes
export QUERY_TIMEOUT_ENABLED=true
```

### Query Validation Configuration

| Variable | Default | Description |
|---------|---------|-------------|
| `QUERY_VALIDATION_ENABLED` | `True` | Enable enhanced query validation |
| `QUERY_REQUIRE_SELECT` | `True` | Require queries to be SELECT statements only |
| `QUERY_MAX_JOINS` | `10` | Maximum number of JOINs allowed (set to empty/null for no limit) |
| `QUERY_MAX_SUBQUERIES` | `5` | Maximum number of subqueries allowed (set to empty/null for no limit) |
| `QUERY_MAX_UNIONS` | `10` | Maximum number of UNION operations allowed (set to empty/null for no limit) |
| `QUERY_MAX_TABLES` | `20` | Maximum number of tables allowed (set to empty/null for no limit) |
| `QUERY_MAX_LENGTH` | `100000` | Maximum query length in characters (set to empty/null for no limit) |

**Example:**
```bash
export QUERY_VALIDATION_ENABLED=true
export QUERY_REQUIRE_SELECT=true
export QUERY_MAX_JOINS=10
export QUERY_MAX_SUBQUERIES=5
export QUERY_MAX_UNIONS=10
export QUERY_MAX_TABLES=20
export QUERY_MAX_LENGTH=100000
```

**Note:** Setting a limit to an empty string or `null` disables that specific limit. For example, to allow unlimited JOINs:
```bash
export QUERY_MAX_JOINS=  # Empty value = no limit
```

### Cache Configuration

| Variable | Default | Description |
|---------|---------|-------------|
| `QUERY_CACHE_ENABLED` | `True` | Enable query result caching |
| `QUERY_CACHE_BACKEND` | `memory` | Cache backend: `memory` or `redis` |
| `QUERY_CACHE_TTL` | `300` | Cache TTL in seconds (5 minutes) |
| `QUERY_CACHE_MAX_SIZE` | `1000` | Maximum number of cached queries (memory backend only) |

**Example:**
```bash
export QUERY_CACHE_ENABLED=true
export QUERY_CACHE_BACKEND=redis  # Use Redis for distributed caching
export QUERY_CACHE_TTL=300
export QUERY_CACHE_MAX_SIZE=1000  # Only used for memory backend
```

### Redis Configuration (for Redis cache backend)

| Variable | Default | Description |
|---------|---------|-------------|
| `REDIS_HOST` | `localhost` | Redis server hostname |
| `REDIS_PORT` | `6379` | Redis server port |
| `REDIS_DB` | `0` | Redis database number |
| `REDIS_PASSWORD` | `` | Redis password (empty = no password) |
| `REDIS_SOCKET_CONNECT_TIMEOUT` | `3` | Redis connection timeout in seconds |

**Example:**
```bash
export REDIS_HOST=localhost
export REDIS_PORT=6379
export REDIS_DB=0
export REDIS_PASSWORD=  # Empty for no password
export REDIS_SOCKET_CONNECT_TIMEOUT=3
```

**Note:** When using Redis backend, the cache is distributed and shared across multiple API instances. This is ideal for production deployments with multiple replicas.

## Configuration File

Create a `.env` file in the project root:

```bash
# Trino Configuration
TRINO_HOST=localhost
TRINO_PORT=8080
TRINO_USER=schemafusion

# FastAPI Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=true

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=text

# View Storage
VIEW_CATALOG=memory
VIEW_SCHEMA=default

# Query Configuration
QUERY_TIMEOUT_SECONDS=300
QUERY_TIMEOUT_ENABLED=true

# Query Validation
QUERY_VALIDATION_ENABLED=true
QUERY_REQUIRE_SELECT=true
QUERY_MAX_JOINS=10
QUERY_MAX_SUBQUERIES=5
QUERY_MAX_UNIONS=10
QUERY_MAX_TABLES=20
QUERY_MAX_LENGTH=100000

# Cache Configuration
QUERY_CACHE_ENABLED=true
QUERY_CACHE_BACKEND=memory  # or "redis" for distributed caching
QUERY_CACHE_TTL=300
QUERY_CACHE_MAX_SIZE=1000

# Redis Configuration (if using Redis backend)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
REDIS_SOCKET_CONNECT_TIMEOUT=3
```

## Trino Connector Configuration

Trino connectors are configured in `docker/trino/catalog/`:

### PostgreSQL Connector

File: `docker/trino/catalog/postgres.properties`

```properties
connector.name=postgresql
connection-url=jdbc:postgresql://postgres:5432/postgres
connection-user=postgres
connection-password=postgres
```

### MongoDB Connector

File: `docker/trino/catalog/mongo.properties`

```properties
connector.name=mongodb
mongodb.connection-url=mongodb://trino:trino@mongo:27017
mongodb.connection-min-size=1
mongodb.connection-max-size=10
```

### Memory Connector

File: `docker/trino/catalog/memory.properties`

```properties
connector.name=memory
```

### Google Sheets Connector

File: `docker/trino/catalog/gsheets.properties`

```properties
connector.name=gsheets
gsheets.credentials-path=/etc/trino/gsheets-credentials.json
gsheets.metadata-sheet-id=${ENV:GSHEETS_METADATA_SHEET_ID}
```

**Setup Requirements:**
1. Enable Google Sheets API in Google Cloud Console
2. Create OAuth2 credentials (Service Account recommended)
3. Place credentials JSON file at `docker/trino/gsheets-credentials.json`
4. Create metadata sheet listing all queryable sheets (see [Google Sheets Setup Guide](google-sheets-setup.md))
5. Set `GSHEETS_METADATA_SHEET_ID` environment variable in `.env` or `docker-compose.yml`
6. Share Google Sheets with service account email

**Configuration:**
- Set `GSHEETS_METADATA_SHEET_ID` in `.env` file or `docker-compose.yml`
- Default value is set in `docker-compose.yml` for development

**Usage:**
```sql
-- List available tables (sheets)
SHOW TABLES FROM gsheets.default;

-- Query a Google Sheet (using table name from metadata sheet)
SELECT * FROM gsheets.default.test;
```

For detailed setup instructions, see [Google Sheets Setup Guide](google-sheets-setup.md) and [Simple Guide](google-sheets-simple-guide.md).

**Note:** Credentials file is excluded from version control (see `.gitignore`).

### CSV Support

**Note**: Trino does not include a native CSV connector. CSV files are imported into PostgreSQL and accessed via the PostgreSQL connector.

#### Import CSV Files

Use the provided script to import CSV files from `docker/trino/csv-data/`:

```bash
./scripts/import_csv_to_postgres.sh
```

This script:
1. Copies CSV files into PostgreSQL container
2. Creates tables (`customers`, `products`, `sales`)
3. Imports data using PostgreSQL `COPY` command

#### Query CSV Data via Trino

After import, query CSV data through Trino:

```sql
-- Query customers
SELECT * FROM postgres.public.customers;

-- Join CSV tables
SELECT c.customer_name, p.product_name, s.quantity, s.amount
FROM postgres.public.sales s
JOIN postgres.public.customers c ON s.customer_id = c.customer_id
JOIN postgres.public.products p ON s.product_id = p.product_id;
```

#### Alternative Options

For other CSV support options (Hive connector, HTTP connector, etc.), see [CSV Support Options](csv-support-options.md).

**CSV files directory**: `docker/trino/csv-data/` contains example CSV files (`customers.csv`, `products.csv`, `sales.csv`).

## Runtime Configuration

### Python Settings

Settings are loaded from:
1. Environment variables (highest priority)
2. `.env` file in project root
3. Default values (lowest priority)

### Configuration Precedence

```python
# 1. Environment variable (highest)
export TRINO_HOST=production-trino

# 2. .env file
TRINO_HOST=dev-trino

# 3. Default value (lowest)
TRINO_HOST=localhost  # in src/core/config.py
```

## Production Configuration

### Recommended Production Settings

```bash
# .env.production
TRINO_HOST=trino.production.internal
TRINO_PORT=8080
TRINO_USER=schemafusion-prod

API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=false

LOG_LEVEL=INFO
LOG_FORMAT=json

VIEW_CATALOG=memory
VIEW_SCHEMA=default
```

### Security Best Practices

1. **Never commit `.env` files** - Add to `.gitignore`
2. **Use secrets management** - Use Kubernetes secrets, AWS Secrets Manager, etc.
3. **Rotate credentials** - Regularly update Trino and data source passwords
4. **Restrict access** - Limit who can access configuration files

## Validation

Configuration is validated at startup. Invalid values will cause the application to fail with clear error messages.

## Configuration Examples

### Development

```bash
# .env.development
TRINO_HOST=localhost
TRINO_PORT=8080
TRINO_USER=schemafusion
LOG_LEVEL=DEBUG
LOG_FORMAT=text
API_RELOAD=true
```

### Production

```bash
# .env.production
TRINO_HOST=trino-cluster.internal
TRINO_PORT=8080
TRINO_USER=schemafusion-prod
LOG_LEVEL=INFO
LOG_FORMAT=json
API_RELOAD=false
```

### Docker Compose

Environment variables can be set in `docker-compose.yml`:

```yaml
services:
  api:
    environment:
      - TRINO_HOST=trino
      - TRINO_PORT=8080
      - LOG_LEVEL=INFO
```
