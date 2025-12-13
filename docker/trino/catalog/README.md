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
- `mysql.properties` - MySQL connector (optional)
- `redis.properties` - Redis connector (optional)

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

### MySQL Connector

**By default, MySQL connector is DISABLED** (no `mysql.properties` file exists).

**Template file:** `mysql.properties.example` (for reference, not loaded by Trino)

To enable MySQL:

1. Ensure MySQL service is running in `docker-compose.yml`:
   ```bash
   docker compose up -d mysql
   ```

2. Copy the example file and configure:
   ```bash
   cp docker/trino/catalog/mysql.properties.example docker/trino/catalog/mysql.properties
   ```

3. Edit `mysql.properties` and adjust if needed:
   - `connection-url` - MySQL connection URL (default: `jdbc:mysql://mysql:3306` for Docker)
   - `connection-user` - MySQL username (default: `root`, or use `trino` if configured)
   - `connection-password` - MySQL password (default: `mysql`, or match your MySQL setup)

4. Restart Trino:
   ```bash
   docker compose restart trino
   ```

5. Query MySQL databases:
   ```sql
   SHOW SCHEMAS FROM mysql;
   SHOW TABLES FROM mysql.your_database;
   SELECT * FROM mysql.your_database.your_table;
   ```

To disable MySQL:

1. Remove `mysql.properties`:
   ```bash
   rm docker/trino/catalog/mysql.properties
   ```
2. Restart Trino

**Important:**
- MySQL connector requires MySQL server to be running
- If `mysql.properties` exists but MySQL is not available, queries will fail (but Trino will start)
- By default, the file doesn't exist, so Trino starts fine without it
- **Future:** Connector configuration will be available via the SchemaFusion UI

### Redis Connector

**By default, Redis connector is DISABLED** (no `redis.properties` file exists).

**Template file:** `redis.properties.example` (for reference, not loaded by Trino)

To enable Redis:

1. Ensure Redis service is running in `docker-compose.yml`:
   ```bash
   docker compose up -d redis
   ```

2. Copy the example file and configure:
   ```bash
   cp docker/trino/catalog/redis.properties.example docker/trino/catalog/redis.properties
   ```

3. Edit `redis.properties` and adjust if needed:
   - `redis.nodes` - Redis server address (default: `redis:6379` for Docker)
   - `redis.password` - Redis password (optional, if Redis is password-protected)
   - `redis.database-index` - Redis database index (optional, default: 0)
   - `redis.key-prefix` - Only query keys matching this prefix (optional)
   - `redis.key-pattern` - Only query keys matching this pattern (optional)

4. Restart Trino:
   ```bash
   docker compose restart trino
   ```

5. Query Redis keys:
   ```sql
   SHOW TABLES FROM redis.default;
   SELECT * FROM redis.default."your-key-pattern";
   ```

**Note:** Redis connector exposes Redis keys as tables. Each key becomes a row with columns for key name, value, and metadata.

To disable Redis:

1. Remove `redis.properties`:
   ```bash
   rm docker/trino/catalog/redis.properties
   ```
2. Restart Trino

**Important:**
- Redis connector requires Redis server to be running
- If `redis.properties` exists but Redis is not available, queries will fail (but Trino will start)
- By default, the file doesn't exist, so Trino starts fine without it
- Redis connector is primarily useful for querying Redis data as tables, not for caching (caching is handled separately)
- **Future:** Connector configuration will be available via the SchemaFusion UI

## Adding New Connectors

To add a new Trino connector:

1. Create a new `.properties` file in this directory
2. Configure the connector according to Trino documentation
3. Restart Trino to load the new catalog
