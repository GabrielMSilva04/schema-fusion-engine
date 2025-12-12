# Trino Catalog Configuration

This directory contains Trino catalog connector configurations.

## Required Catalogs

These catalogs are required for SchemaFusion to function:

- `postgres.properties` - PostgreSQL connector (required)
- `mongo.properties` - MongoDB connector (required)
- `memory.properties` - Memory connector for fusion views (required)

## Optional Catalogs

These catalogs are optional and can be removed if not needed:

- `gsheets.properties` - Google Sheets connector (optional)
- `kafka.properties` - Kafka connector (optional)

### Google Sheets Connector

**By default, Google Sheets connector is DISABLED** (no `gsheets.properties` file exists).

To enable Google Sheets:

1. Copy the example file:
   ```bash
   cp docker/trino/catalog/gsheets.properties.example docker/trino/catalog/gsheets.properties
   ```

2. Set `GSHEETS_METADATA_SHEET_ID` environment variable in `.env` or `docker-compose.yml`:
   ```bash
   # In .env file
   GSHEETS_METADATA_SHEET_ID=your-metadata-sheet-id-here
   ```

3. Place credentials file at `docker/trino/gsheets-credentials.json`

4. Restart Trino:
   ```bash
   docker compose restart trino
   ```

To disable Google Sheets:

1. Remove `gsheets.properties`:
   ```bash
   rm docker/trino/catalog/gsheets.properties
   ```
2. Restart Trino

**Note:** The `gsheets.properties.example` file is a template and can be kept. Only remove `gsheets.properties` if you want to disable the connector.

**Important:**
- If `gsheets.properties` exists but `GSHEETS_METADATA_SHEET_ID` is not set, Trino will fail to start
- To avoid this, only create `gsheets.properties` when you're ready to configure Google Sheets
- By default, the file doesn't exist, so Trino starts fine without it

### Kafka Connector

**By default, Kafka connector is DISABLED** (no `kafka.properties` file exists).

To enable Kafka:

1. Ensure Kafka and Zookeeper services are running in `docker-compose.yml`:
   ```bash
   docker compose up -d zookeeper kafka
   ```

2. Copy the example file:
   ```bash
   cp docker/trino/catalog/kafka.properties.example docker/trino/catalog/kafka.properties
   ```

3. Edit `kafka.properties` and configure:
   - `kafka.nodes` - Kafka broker address (use `kafka:29092` for Docker)
   - `kafka.table-names` - List of topics to expose as tables (comma-separated)

4. Restart Trino:
   ```bash
   docker compose restart trino
   ```

5. Query Kafka topics:
   ```sql
   SHOW TABLES FROM kafka.default;
   SELECT * FROM kafka.default."your-topic-name";
   ```

To disable Kafka:

1. Remove `kafka.properties`:
   ```bash
   rm docker/trino/catalog/kafka.properties
   ```
2. Restart Trino

**Note:** The `kafka.properties.example` file is a template and can be kept. Only remove `kafka.properties` if you want to disable the connector.

**Important:**
- Kafka connector requires Kafka broker to be running
- If `kafka.properties` exists but Kafka is not available, queries will fail (but Trino will start)
- By default, the file doesn't exist, so Trino starts fine without it

## Adding New Connectors

To add a new Trino connector:

1. Create a new `.properties` file in this directory
2. Configure the connector according to Trino documentation
3. Restart Trino to load the new catalog
