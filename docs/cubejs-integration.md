# Cube.js Integration Guide

## Overview

Cube.js is **OPTIONAL** and integrated with SchemaFusion Engine to provide OLAP (Online Analytical Processing) capabilities on top of fusion views.

> **Note**: For most UI features, you'll use the direct SQL query endpoint (`/fusion/query`) instead. Cube.js is only needed for advanced analytics dashboards. See [Cube.js vs Direct Queries](./cubejs-vs-direct-queries.md) for guidance.

Cube.js enables:

- **Pre-aggregations**: Pre-computed aggregations for faster queries
- **Scheduled Refresh**: Automatic refresh of pre-aggregations
- **Analytical Queries**: Complex analytical queries with measures and dimensions
- **API Integration**: RESTful API for querying cubes

## Architecture

```
┌─────────────────┐
│   FastAPI       │
│   (SchemaFusion)│
└────────┬────────┘
         │
         │ HTTP Proxy
         │
┌────────▼────────┐
│   Cube.js API   │
│   (Port 4000)   │
└────────┬────────┘
         │
         │ SQL Queries
         │
┌────────▼────────┐
│     Trino       │
│  (Port 8080)    │
└─────────────────┘
```

## Configuration

### Docker Compose

Cube.js is configured in `docker-compose.yml`:

```yaml
cubejs:
  image: cubejs/cube:latest
  ports:
    - "${CUBEJS_PORT:-4000}:4000"
  environment:
    - CUBEJS_DEV_MODE=${CUBEJS_DEV_MODE:-true}
    - CUBEJS_API_SECRET=${CUBEJS_API_SECRET:-test-secret-change-in-production}
    - CUBEJS_DB_TYPE=trino
    - CUBEJS_DB_HOST=${CUBEJS_DB_HOST:-trino}
    - CUBEJS_DB_PORT=8080
    - CUBEJS_DB_NAME=memory
    - CUBEJS_DB_SCHEMA=default
    - CUBEJS_CACHE_AND_QUEUE_DRIVER=cubestore
    - CUBEJS_PRE_AGGREGATIONS_SCHEMA=pre_aggregations
  volumes:
    - ./docker/cubejs/cube.js:/cube/conf/cube.js:ro
    - ./docker/cubejs/schema:/cube/conf/schema
    - ./docker/cubejs/.cubestore:/cube/.cubestore
```

### Important Configuration Notes

1. **Cache and Queue Driver**: Cube.js supports `cubestore` or `memory` only. Redis is not supported as a cache/queue driver in Cube.js, but can be used for other purposes.

2. **Pre-aggregations Schema**: Set to `pre_aggregations` to store pre-computed aggregations in a separate schema.

3. **Database Connection**: Cube.js connects to Trino using the `trino` connector, querying the `memory.default` catalog/schema where fusion views are stored.

## API Endpoints

SchemaFusion provides proxy endpoints for Cube.js:

### 1. Health Check

```http
GET /cubejs/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "cubejs",
  "url": "http://cubejs:4000"
}
```

### 2. Execute Query

```http
POST /cubejs/query
```

**Request Body:**
```json
{
  "measures": ["GlobalCustomers.count"],
  "dimensions": ["GlobalCustomers.email"],
  "timeDimensions": []
}
```

**Response:**
```json
{
  "queryType": "regularQuery",
  "results": [
    {
      "query": {
        "measures": ["GlobalCustomers.count"],
        "dimensions": ["GlobalCustomers.email"]
      },
      "data": [
        {
          "GlobalCustomers.email": "alice@example.com",
          "GlobalCustomers.count": "10"
        }
      ]
    }
  ]
}
```

### 3. Get Metadata

```http
GET /cubejs/meta
```

**Response:**
```json
{
  "cubes": [
    {
      "name": "GlobalCustomers",
      "measures": [
        {
          "name": "count",
          "type": "number"
        }
      ],
      "dimensions": [
        {
          "name": "email",
          "type": "string"
        }
      ]
    }
  ]
}
```

## Cube Schema

Cube schemas are defined in `docker/cubejs/schema/` directory. Currently, there's a `FusionViews.js` schema that:

1. **Lists Fusion Views**: Dynamically discovers fusion views from Trino's `information_schema.tables`
2. **Example Cube**: `GlobalCustomers` cube that queries a fusion view

### Example Schema

```javascript
cube(`GlobalCustomers`, {
  sql: `SELECT * FROM memory.default.global_customers_fusion`,

  measures: {
    count: {
      type: `count`,
    },
  },

  dimensions: {
    id: {
      sql: `id`,
      type: `string`,
    },
    email: {
      sql: `email`,
      type: `string`,
    },
    name: {
      sql: `name`,
      type: `string`,
    },
  },
});
```

## Authentication

Cube.js uses JWT tokens for authentication. SchemaFusion generates tokens automatically:

- **Token Secret**: Set via `CUBEJS_API_SECRET` environment variable
- **Token Expiry**: 1 hour
- **Algorithm**: HS256

The API endpoints automatically include the JWT token in requests to Cube.js.

## Integration with UI

For UI integration, you can:

1. **Use Cube.js Frontend SDKs**:
   - React: `@cubejs-client/react`
   - Vue: `@cubejs-client/vue`
   - Angular: `@cubejs-client/core`

2. **Query via SchemaFusion API**:
   - Use `/cubejs/query` endpoint
   - Use `/cubejs/meta` to discover available cubes

3. **Direct Cube.js Connection** (if needed):
   - Connect to `http://localhost:4000` (or configured port)
   - Use JWT token from SchemaFusion API

## Troubleshooting

### Error: "Only 'cubestore' or 'memory' are supported for cacheAndQueueDriver"

**Solution**: Set `CUBEJS_CACHE_AND_QUEUE_DRIVER=cubestore` (not `redis`). Redis is not supported as a cache/queue driver in Cube.js.

### Cube.js can't connect to Trino

**Check**:
1. Trino is healthy: `docker compose ps trino`
2. Trino is accessible from Cube.js container: `docker compose exec cubejs curl http://trino:8080/v1/info`
3. Database configuration matches Trino setup

### Pre-aggregations not refreshing

**Check**:
1. `CUBEJS_SCHEDULED_REFRESH_DEFAULT=true` is set
2. Cube Store is running (check logs: `docker compose logs cubejs`)
3. Pre-aggregations schema exists in Trino

### Schema changes not reflected

**Solution**: Restart Cube.js container after schema changes:
```bash
docker compose restart cubejs
```

## Next Steps

1. **Dynamic Schema Generation**: Automatically generate Cube.js schemas from fusion views
2. **Pre-aggregation Optimization**: Configure pre-aggregations for common queries
3. **UI Integration**: Build dashboard using Cube.js frontend SDKs
4. **Performance Tuning**: Optimize Cube.js configuration for production workloads

## References

- [Cube.js Documentation](https://cube.dev/docs)
- [Cube.js Trino Driver](https://cube.dev/docs/config/databases/trino)
- [Cube.js API Reference](https://cube.dev/docs/rest-api)
