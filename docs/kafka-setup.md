# Kafka Connector Setup Guide

This guide explains how to set up and use the Kafka connector in SchemaFusion Engine.

## Overview

The Kafka connector allows Trino to query data from Kafka topics as if they were database tables. This enables real-time analytics on streaming data sources.

## Prerequisites

- Docker and Docker Compose installed
- Kafka and Zookeeper services running (included in `docker-compose.yml`)

## Quick Start

### 1. Start Kafka Services

Kafka and Zookeeper are already configured in `docker-compose.yml`. Start them:

```bash
docker compose up -d zookeeper kafka
```

Wait for services to be healthy:

```bash
docker compose ps
```

### 2. Enable Kafka Connector

Copy the example configuration:

```bash
cp docker/trino/catalog/kafka.properties.example docker/trino/catalog/kafka.properties
```

### 3. Configure Kafka Connector

Edit `docker/trino/catalog/kafka.properties`:

```properties
connector.name=kafka
kafka.nodes=kafka:29092
kafka.table-names=events.sales,events.users,logs.app
kafka.hide-internal-columns=true
```

**Configuration options:**

- `kafka.nodes`: Kafka broker address
  - Use `kafka:29092` for Docker internal network
  - Use `localhost:9092` for external access
- `kafka.table-names`: Comma-separated list of topics to expose as tables
  - Format: `schema.table` (schema is optional, defaults to `default`)
  - Example: `tpch.customer,tpch.orders,events.sales`
  - Leave empty to auto-discover all topics (not recommended for production)
- `kafka.hide-internal-columns`: Set to `false` to see Kafka internal columns

### 4. Restart Trino

```bash
docker compose restart trino
```

### 5. Verify Connection

Check if Kafka catalog is available:

```sql
SHOW CATALOGS;
```

You should see `kafka` in the list.

List tables in Kafka catalog:

```sql
SHOW TABLES FROM kafka.default;
```

Query a Kafka topic:

```sql
SELECT * FROM kafka.default."your-topic-name" LIMIT 10;
```

## Advanced Configuration

### Schema Registry (Avro/JSON Schema)

To use Confluent Schema Registry for Avro or JSON Schema support:

1. Add Schema Registry service to `docker-compose.yml`:

```yaml
schema-registry:
  image: confluentinc/cp-schema-registry:7.6.0
  container_name: schemafusion-schema-registry
  ports:
    - "8081:8081"
  networks:
    - schemafusion-net
  depends_on:
    - kafka
  environment:
    SCHEMA_REGISTRY_HOST_NAME: schema-registry
    SCHEMA_REGISTRY_KAFKASTORE_BOOTSTRAP_SERVERS: kafka:29092
```

2. Update `kafka.properties`:

```properties
kafka.table-description-supplier=CONFLUENT
kafka.confluent-schema-registry-url=http://schema-registry:8081
```

### Security Configuration

For SASL/SSL authentication, add to `kafka.properties`:

```properties
kafka.security-protocol=SASL_PLAINTEXT
kafka.sasl.mechanism=PLAIN
kafka.sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule required username="user" password="pass";
```

### Message Format Configuration

Kafka connector supports multiple message formats:

- **Raw**: Default, treats messages as raw bytes
- **Avro**: Requires Schema Registry
- **JSON**: Can use Schema Registry or raw JSON
- **Protobuf**: Requires Schema Registry

Configure in `kafka.properties`:

```properties
# For Avro with Schema Registry
kafka.table-description-supplier=CONFLUENT
kafka.confluent-schema-registry-url=http://schema-registry:8081
```

## Usage Examples

### Query Kafka Topics

```sql
-- List all topics
SHOW TABLES FROM kafka.default;

-- Query a topic
SELECT * FROM kafka.default."sales-events" LIMIT 100;

-- Query with filters
SELECT * FROM kafka.default."user-events"
WHERE _message_corrupt IS NULL
ORDER BY _partition_offset DESC
LIMIT 10;
```

### Create Fusion Views with Kafka

You can create fusion views that combine Kafka topics with other data sources:

```sql
-- Example: Join Kafka events with PostgreSQL users
CREATE VIEW memory.default.sales_with_users AS
SELECT
  k.event_id,
  k.user_id,
  k.amount,
  p.name as user_name,
  p.email
FROM kafka.default."sales-events" k
JOIN postgres.public.users p ON k.user_id = p.id;
```

### Star Schema with Kafka

Create star schemas using Kafka topics as fact tables:

```bash
POST /star-schema/create
{
  "name": "sales_events_star",
  "fact_table": {
    "source_view": "kafka.default.\"sales-events\"",
    "measures": [
      {"name": "total_amount", "expression": "SUM(amount)"},
      {"name": "event_count", "expression": "COUNT(*)"}
    ],
    "dimension_keys": ["user_id", "product_id"]
  },
  "dimensions": [
    {
      "name": "users",
      "source_view": "postgres.public.users",
      "attributes": ["id", "name", "email"]
    }
  ]
}
```

## Troubleshooting

### Kafka Catalog Not Appearing

1. Check if `kafka.properties` exists:
   ```bash
   ls -la docker/trino/catalog/kafka.properties
   ```

2. Check Trino logs:
   ```bash
   docker compose logs trino | grep -i kafka
   ```

3. Verify Kafka is running:
   ```bash
   docker compose ps kafka
   ```

### Connection Errors

If you see connection errors:

1. Verify Kafka broker address:
   - For Docker: `kafka:29092`
   - For external: `localhost:9092`

2. Check network connectivity:
   ```bash
   docker compose exec trino ping kafka
   ```

3. Verify Kafka is healthy:
   ```bash
   docker compose exec kafka kafka-broker-api-versions --bootstrap-server localhost:9092
   ```

### Topic Not Found

If a topic doesn't appear:

1. Verify topic exists in Kafka:
   ```bash
   docker compose exec kafka kafka-topics --list --bootstrap-server localhost:9092
   ```

2. Check `kafka.table-names` configuration includes the topic

3. Restart Trino after configuration changes

### Message Format Issues

If messages appear corrupted:

1. Check `_message_corrupt` column:
   ```sql
   SELECT _message_corrupt, COUNT(*)
   FROM kafka.default."your-topic"
   GROUP BY _message_corrupt;
   ```

2. Verify message format matches configuration (Avro, JSON, etc.)

3. For Avro, ensure Schema Registry is configured and running

## Disabling Kafka Connector

To disable the Kafka connector:

1. Remove the properties file:
   ```bash
   rm docker/trino/catalog/kafka.properties
   ```

2. Restart Trino:
   ```bash
   docker compose restart trino
   ```

**Note:** Trino will start fine without `kafka.properties`. The connector is completely optional.

## Best Practices

1. **Explicit Topic List**: Always specify `kafka.table-names` in production to avoid auto-discovery issues

2. **Schema Organization**: Use schema names to organize topics:
   ```properties
   kafka.table-names=events.sales,events.users,logs.app,logs.error
   ```

3. **Hide Internal Columns**: Set `kafka.hide-internal-columns=true` unless debugging

4. **Resource Limits**: Kafka queries can be resource-intensive. Monitor Trino resource usage

5. **Message Format**: Use Schema Registry for structured data (Avro, JSON Schema) for better type handling

## References

- [Trino Kafka Connector Documentation](https://trino.io/docs/current/connector/kafka.html)
- [Kafka Documentation](https://kafka.apache.org/documentation/)
- [Confluent Schema Registry](https://docs.confluent.io/platform/current/schema-registry/index.html)
