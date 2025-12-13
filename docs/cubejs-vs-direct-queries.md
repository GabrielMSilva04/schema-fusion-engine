# Cube.js vs Direct SQL Queries: When to Use What

## TL;DR

**Cube.js is OPTIONAL** - Your UI can work perfectly fine without it. You have two options:

1. **Direct SQL Queries** (`/fusion/query`) - Use this for most UI features
2. **Cube.js** (`/cubejs/query`) - Use this only if you need advanced analytics/dashboards

## What Cube.js Actually Does

Cube.js is an **analytical API layer** that sits on top of your data. It's designed for:

### ✅ What Cube.js is Good For

1. **Pre-aggregations**: Pre-compute expensive aggregations (e.g., "total sales by month")
   - Example: Instead of running `SELECT SUM(amount) FROM orders GROUP BY month` every time, Cube.js pre-computes it
   - Result: Faster dashboard queries

2. **Complex Analytical Queries**: Measures, dimensions, time-based analysis
   - Example: "Show revenue by product category, filtered by date range, grouped by month"
   - Cube.js provides a structured query language for this

3. **Dashboard/BI Tools**: If you're building analytics dashboards
   - Example: Charts showing "Sales over time", "Top customers", "Revenue by region"

4. **Automatic Refresh**: Scheduled refresh of pre-aggregated data

### ❌ What Cube.js is NOT For

1. **Simple Data Browsing**: Just viewing tables/rows
2. **Ad-hoc SQL Queries**: Writing custom SQL queries
3. **Data Management**: Creating/updating/deleting data
4. **Schema Discovery**: Browsing catalogs, schemas, tables

## Your UI Options

### Option 1: Direct SQL Queries (Recommended for Most Features)

**Use `/fusion/query` endpoint** - This is what you'll use for most UI features:

```typescript
// In your React UI
const executeQuery = async (sql: string) => {
  const response = await fetch('/api/fusion/query', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': apiKey,
    },
    body: JSON.stringify({
      query: sql,
      max_rows: 1000,
    }),
  });
  return response.json();
};

// Example: Browse a table
const data = await executeQuery(
  'SELECT * FROM postgres.public.users LIMIT 100'
);

// Example: Query a fusion view
const fusionData = await executeQuery(
  'SELECT * FROM memory.default.global_customers_fusion'
);
```

**When to use:**
- ✅ Query editor (users write SQL)
- ✅ Data browser (viewing tables)
- ✅ Fusion view queries
- ✅ Ad-hoc queries
- ✅ Most of your UI features

### Option 2: Cube.js (Only for Analytics/Dashboards)

**Use `/cubejs/query` endpoint** - Only if you're building analytics:

```typescript
// In your React UI
const queryCube = async (measures: string[], dimensions: string[]) => {
  const response = await fetch('/api/cubejs/query', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': apiKey,
    },
    body: JSON.stringify({
      measures,
      dimensions,
      timeDimensions: [],
    }),
  });
  return response.json();
};

// Example: Analytics query
const analytics = await queryCube(
  ['GlobalCustomers.count'],
  ['GlobalCustomers.email']
);
```

**When to use:**
- ✅ Analytics dashboards
- ✅ Pre-aggregated reports
- ✅ Time-series analysis
- ✅ Complex aggregations that need caching

## Architecture Comparison

### Without Cube.js (Simpler)

```
┌─────────────┐
│   React UI  │
└──────┬──────┘
       │
       │ HTTP
       │
┌──────▼──────────┐
│  FastAPI        │
│  /fusion/query  │
└──────┬──────────┘
       │
       │ SQL
       │
┌──────▼──────┐
│   Trino     │
└─────────────┘
```

**Pros:**
- ✅ Simpler architecture
- ✅ Direct SQL control
- ✅ No extra service to manage
- ✅ Works for 90% of use cases

**Cons:**
- ❌ No pre-aggregations
- ❌ Slower for complex analytics
- ❌ No automatic caching

### With Cube.js (For Analytics)

```
┌─────────────┐
│   React UI  │
└──────┬──────┘
       │
       ├──────────────┐
       │              │
       │ HTTP         │ HTTP
       │              │
┌──────▼──────────┐  ┌▼──────────────┐
│  FastAPI        │  │  FastAPI       │
│  /fusion/query  │  │  /cubejs/query │
└──────┬──────────┘  └──────┬─────────┘
       │                    │
       │ SQL                │ Cube Query
       │                    │
┌──────▼──────┐      ┌──────▼──────────┐
│   Trino     │      │   Cube.js       │
└─────────────┘      └──────┬──────────┘
                            │
                            │ SQL
                            │
                     ┌──────▼──────┐
                     │   Trino     │
                     └─────────────┘
```

**Pros:**
- ✅ Pre-aggregations for faster analytics
- ✅ Structured query language for analytics
- ✅ Automatic refresh
- ✅ Better for dashboards

**Cons:**
- ❌ More complex architecture
- ❌ Extra service to manage
- ❌ Need to define cube schemas
- ❌ Overkill for simple UIs

## Recommendation for Your UI

### Start Without Cube.js

For your initial UI implementation, **use direct SQL queries** (`/fusion/query`):

1. **Query Editor**: Users write SQL → use `/fusion/query`
2. **Data Browser**: Browse tables → use `/fusion/query` with `SELECT * FROM ...`
3. **Fusion Views**: Query fusion views → use `/fusion/query`
4. **Connector Management**: Use `/connectors` endpoints
5. **Discovery**: Use `/discovery` endpoints

### Add Cube.js Later (If Needed)

Only add Cube.js if you need:

1. **Analytics Dashboard**: Charts, KPIs, reports
2. **Pre-aggregations**: Frequently run expensive aggregations
3. **Time-series Analysis**: Date-based analytics
4. **Performance**: Slow queries that need caching

## Example UI Feature Mapping

| UI Feature | Endpoint | Use Cube.js? |
|------------|----------|-------------|
| SQL Query Editor | `/fusion/query` | ❌ No |
| Data Browser | `/fusion/query` | ❌ No |
| Table Viewer | `/fusion/query` | ❌ No |
| Fusion View List | `/fusion/views` | ❌ No |
| Connector Management | `/connectors` | ❌ No |
| Schema Discovery | `/discovery` | ❌ No |
| Analytics Dashboard | `/cubejs/query` | ✅ Yes |
| Revenue Reports | `/cubejs/query` | ✅ Yes |
| Time-series Charts | `/cubejs/query` | ✅ Yes |
| Pre-aggregated Views | `/cubejs/query` | ✅ Yes |

## Code Example: UI Without Cube.js

```typescript
// src/api/client.ts
import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'X-API-Key': localStorage.getItem('api_key'),
  },
});

// Query execution
export const executeQuery = async (query: string, maxRows = 1000) => {
  const response = await api.post('/fusion/query', {
    query,
    max_rows: maxRows,
  });
  return response.data;
};

// Discovery
export const listCatalogs = async () => {
  const response = await api.get('/discovery/catalogs');
  return response.data;
};

export const listTables = async (catalog: string, schema: string) => {
  const response = await api.get(
    `/discovery/tables?catalog=${catalog}&schema=${schema}`
  );
  return response.data;
};

// Fusion views
export const listFusionViews = async (catalog: string, schema: string) => {
  const response = await api.get(
    `/fusion/views?catalog=${catalog}&schema=${schema}`
  );
  return response.data;
};

// Connectors
export const listConnectors = async () => {
  const response = await api.get('/connectors');
  return response.data;
};
```

This covers **99% of your UI needs** without Cube.js!

## When You'd Actually Need Cube.js

You'd add Cube.js if you're building something like:

```typescript
// Analytics Dashboard Component
const AnalyticsDashboard = () => {
  const { data } = useQuery({
    queryKey: ['analytics', 'revenue'],
    queryFn: async () => {
      const response = await api.post('/cubejs/query', {
        measures: ['Orders.totalRevenue'],
        dimensions: ['Orders.productCategory'],
        timeDimensions: [
          {
            dimension: 'Orders.createdAt',
            granularity: 'month',
          },
        ],
      });
      return response.data;
    },
  });

  return <LineChart data={data} />;
};
```

But for a **data management/admin UI**, you don't need this!

## Summary

**For your UI:**
- ✅ **Use `/fusion/query`** for everything (query editor, data browser, etc.)
- ✅ **Use `/discovery`** for schema browsing
- ✅ **Use `/connectors`** for connector management
- ✅ **Use `/fusion/views`** for fusion view management
- ❌ **Skip Cube.js** unless you're building analytics dashboards

**Cube.js is a nice-to-have, not a requirement!**
