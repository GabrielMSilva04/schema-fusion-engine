# CSV Support Options for Trino

Trino does not include a native CSV connector. This document outlines the available options to add CSV support.

## Option 1: Import CSV into PostgreSQL (Recommended - Simplest)

**Pros:**
- ✅ Simple and straightforward
- ✅ PostgreSQL connector already configured
- ✅ No additional infrastructure needed
- ✅ Full SQL support (indexes, constraints, etc.)

**Cons:**
- ❌ Requires import step
- ❌ CSV files must be imported before querying

**Implementation:**

```bash
# Copy CSV files into PostgreSQL container
docker compose cp docker/trino/csv-data/customers.csv postgres:/tmp/

# Import CSV into PostgreSQL
docker compose exec postgres psql -U postgres -d postgres -c "
  CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER,
    customer_name VARCHAR(255),
    email VARCHAR(255),
    city VARCHAR(100),
    country VARCHAR(100)
  );

  COPY customers FROM '/tmp/customers.csv' WITH CSV HEADER;
"
```

Then query via Trino: `SELECT * FROM postgres.public.customers`

## Option 2: Hive Connector with CSV SerDe

**Pros:**
- ✅ Native CSV support (no import step)
- ✅ Can read CSV files directly
- ✅ Better for large CSV files (GB+)
- ✅ Data lake architecture

**Cons:**
- ❌ Requires Hive Metastore Service (HMS) - additional Docker service
- ❌ Requires file system configuration (HDFS, S3, or local filesystem)
- ❌ More complex setup and maintenance
- ❌ Overkill for small CSV files
- ❌ Additional resource usage (Hive Metastore)

**When to Use:**
- Large CSV files (GB+)
- Need to query CSV directly without import
- Already have Hive Metastore infrastructure
- Building a data lake architecture

**Implementation:**

According to [Trino Hive Connector documentation](https://trino.io/docs/current/connector/hive.html), CSV support uses `org.apache.hadoop.hive.serde2.OpenCSVSerde`.

1. **Add Hive Metastore service to docker-compose.yml:**
```yaml
hive-metastore:
  image: apache/hive:latest
  container_name: schemafusion-hive-metastore
  environment:
    - SERVICE_NAME=metastore
    - DB_DRIVER=postgres
    - SERVICE_OPTS=-Djavax.jdo.option.ConnectionDriverName=org.postgresql.Driver
    - DB_URI=jdbc:postgresql://postgres:5432/hive_metastore
    - DB_USER=postgres
    - DB_PASS=postgres
  depends_on:
    postgres:
      condition: service_healthy
  networks:
    - schemafusion-net
```

2. **Configure Hive connector:**
```properties
# docker/trino/catalog/hive.properties
connector.name=hive
hive.metastore.uri=thrift://hive-metastore:9083
hive.metastore.timeout=10s
# For local filesystem (if not using HDFS/S3)
hive.non-managed-table-writes-enabled=true
```

3. **Create external table with CSV SerDe:**
```sql
CREATE TABLE hive.default.customers (
    customer_id INTEGER,
    customer_name VARCHAR(255),
    email VARCHAR(255),
    city VARCHAR(100),
    country VARCHAR(100)
)
WITH (
    format = 'CSV',
    csv_separator = ',',
    csv_header = true,
    external_location = 'file:///etc/trino/csv-data/'
);
```

**Note:** This approach adds significant complexity. Only recommended if you specifically need native CSV support without import.

## Option 3: Example HTTP Connector

**Pros:**
- ✅ Can read CSV over HTTP
- ✅ No import required
- ✅ Simple HTTP server setup

**Cons:**
- ❌ Connector not included in default Trino distribution
- ❌ Requires building/installing plugin
- ❌ Needs HTTP server to serve CSV files

**Implementation:**

1. Build `trino-example-http` plugin
2. Install plugin in Trino
3. Set up HTTP server to serve CSV files
4. Configure connector

## Option 4: Custom CSV Connector Plugin

**Pros:**
- ✅ Full control over CSV parsing
- ✅ Optimized for CSV format
- ✅ Can add custom features

**Cons:**
- ❌ Requires Java development
- ❌ Plugin development and maintenance
- ❌ Most complex option

## Recommendation

**✅ Recommended: Option 1 (PostgreSQL Import)**

**For Development/Testing:** Use **Option 1** (PostgreSQL import) - simplest and already available.

**For Production:**
- **Continue with Option 1** if CSV files are small-medium (< 10GB) and simplicity is preferred
- **Consider Option 2 (Hive Connector)** only if:
  - CSV files are very large (GB+)
  - You need to query CSV directly without import step
  - You already have Hive Metastore infrastructure
  - You're building a data lake architecture

**Why PostgreSQL Import is Better for SchemaFusion:**
- ✅ No additional infrastructure needed
- ✅ Simple and maintainable
- ✅ Already working and tested
- ✅ Sufficient for schema fusion use case (small example data)
- ✅ Full SQL support (indexes, constraints, etc.)
- ✅ Better performance for small-medium datasets

**When Hive Makes Sense:**
- Building a data lake with petabytes of data
- Need to query CSV files directly from object storage (S3, HDFS)
- Already have Hive Metastore in your infrastructure
- CSV files are too large to import into PostgreSQL

## Current Implementation

We're using **Option 1** (PostgreSQL import) as it's the simplest and requires no additional infrastructure.

### Quick Start

```bash
# Import example CSV files into PostgreSQL
./scripts/import_csv_to_postgres.sh

# Query via Trino
docker compose exec trino trino --execute "SELECT * FROM postgres.public.customers"
```
