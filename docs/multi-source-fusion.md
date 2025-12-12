# Multi-Source Fusion Guide

This guide explains how to create fusion views that combine data from 3 or more data sources using SchemaFusion Engine.

## Overview

Multi-source fusion allows you to create unified views across multiple heterogeneous data sources. SchemaFusion supports two fusion types:

- **JOIN (Vertical Partitioning)**: Combines columns from multiple sources based on join keys
- **UNION ALL (Horizontal Partitioning)**: Combines rows from multiple sources with matching schemas

## API Endpoint

**POST** `/fusion/create-multi-view`

### Request Body

```json
{
  "view_name": "global_customers",
  "sources": [
    {
      "catalog": "postgres",
      "schema": "public",
      "table": "users",
      "alias": "p"
    },
    {
      "catalog": "mongo",
      "schema": "testdb",
      "table": "customers",
      "alias": "m"
    },
    {
      "catalog": "postgres",
      "schema": "public",
      "table": "clients",
      "alias": "c"
    }
  ],
  "matches": [
    {
      "global": "customer_id",
      "mappings": [
        {"source": "p", "column": "id"},
        {"source": "m", "column": "_id"},
        {"source": "c", "column": "client_id"}
      ]
    },
    {
      "global": "name",
      "mappings": [
        {"source": "p", "column": "name"},
        {"source": "m", "column": "full_name"},
        {"source": "c", "column": "name"}
      ]
    }
  ],
  "fusion_type": "join",
  "join_keys": [
    {"source": "p", "column": "id"},
    {"source": "m", "column": "_id"},
    {"source": "c", "column": "client_id"}
  ],
  "enable_type_coercion": true
}
```

### Parameters

- **view_name** (required): Name for the fusion view
- **sources** (required): List of 2-10 source definitions
  - **catalog**: Trino catalog name
  - **schema**: Schema name
  - **table**: Table name
  - **alias**: Alias for this source in SQL
- **matches** (required): Column mappings across sources
  - **global**: Unified column name
  - **mappings**: List of source-specific column mappings
- **fusion_type** (optional): `"join"` or `"union"` (default: `"join"`)
- **join_keys** (required for JOIN): List of join key definitions
- **enable_type_coercion** (optional): Enable automatic type coercion (default: `true`)

## Examples

### Example 1: Three-Way JOIN

Combine user data from PostgreSQL, MongoDB, and another PostgreSQL table:

```bash
curl -X POST "http://localhost:8000/fusion/create-multi-view" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "view_name": "unified_users",
    "sources": [
      {"catalog": "postgres", "schema": "public", "table": "users", "alias": "u"},
      {"catalog": "mongo", "schema": "testdb", "table": "profiles", "alias": "p"},
      {"catalog": "postgres", "schema": "public", "table": "orders", "alias": "o"}
    ],
    "matches": [
      {
        "global": "user_id",
        "mappings": [
          {"source": "u", "column": "id"},
          {"source": "p", "column": "user_id"},
          {"source": "o", "column": "user_id"}
        ]
      },
      {
        "global": "name",
        "mappings": [
          {"source": "u", "column": "name"},
          {"source": "p", "column": "full_name"}
        ]
      }
    ],
    "fusion_type": "join",
    "join_keys": [
      {"source": "u", "column": "id"},
      {"source": "p", "column": "user_id"},
      {"source": "o", "column": "user_id"}
    ]
  }'
```

### Example 2: UNION ALL Across Multiple Sources

Combine customer data from multiple sources:

```bash
curl -X POST "http://localhost:8000/fusion/create-multi-view" \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "view_name": "all_customers",
    "sources": [
      {"catalog": "postgres", "schema": "public", "table": "customers", "alias": "p"},
      {"catalog": "mongo", "schema": "testdb", "table": "clients", "alias": "m"},
      {"catalog": "postgres", "schema": "public", "table": "users", "alias": "u"}
    ],
    "matches": [
      {
        "global": "id",
        "mappings": [
          {"source": "p", "column": "id"},
          {"source": "m", "column": "_id"},
          {"source": "u", "column": "id"}
        ]
      },
      {
        "global": "name",
        "mappings": [
          {"source": "p", "column": "name"},
          {"source": "m", "column": "name"},
          {"source": "u", "column": "name"}
        ]
      },
      {
        "global": "email",
        "mappings": [
          {"source": "p", "column": "email"},
          {"source": "u", "column": "email"}
        ]
      }
    ],
    "fusion_type": "union",
    "enable_type_coercion": true
  }'
```

## Automatic Join Key Detection

If `join_keys` is not provided, SchemaFusion will attempt to automatically detect join keys based on:

1. Common ID column patterns (`id`, `_id`, `user_id`, etc.)
2. Column matches across all sources
3. Column names that exist in all sources

## Type Coercion

When `enable_type_coercion` is `true`, SchemaFusion automatically handles type mismatches:

- **Numeric types** → `DOUBLE`
- **String types** → `VARCHAR`
- **Date/time types** → `TIMESTAMP`
- **MongoDB ObjectId** → `VARCHAR`

This ensures UNION ALL operations work correctly even when sources have different column types.

## Validation

The API validates:

- Minimum 2 sources, maximum 10 sources
- All required fields present (catalog, schema, table, alias)
- No duplicate aliases
- Join keys provided for JOIN fusion type

## Best Practices

1. **Use descriptive aliases**: Short, meaningful aliases make SQL more readable
2. **Map all common columns**: Include all columns you want in the final view
3. **Handle missing columns**: Use NULL padding for columns that don't exist in all sources
4. **Test with small datasets**: Validate fusion logic before applying to large datasets
5. **Monitor performance**: Multi-source JOINs can be expensive; consider indexing join keys

## Limitations

- Maximum 10 sources per fusion view
- JOIN performance degrades with more sources
- UNION ALL requires consistent column ordering
- Type coercion may lose precision (e.g., DECIMAL → DOUBLE)

## Troubleshooting

**Error: "At least 2 sources required"**
- Ensure you provide at least 2 sources in the `sources` array

**Error: "Duplicate aliases found"**
- Each source must have a unique alias

**Error: "Missing required fields"**
- Ensure each source has `catalog`, `schema`, `table`, and `alias`

**Error: "Join keys required for JOIN fusion type"**
- Provide `join_keys` when using `fusion_type: "join"`, or let the system auto-detect

## Related Documentation

- [Schema Matching Guide](docs/requirements-analysis.md) - Learn about schema matching
- [API Documentation](http://localhost:8000/docs) - Interactive API documentation
- [Architecture Overview](docs/architecture.md) - System architecture details
