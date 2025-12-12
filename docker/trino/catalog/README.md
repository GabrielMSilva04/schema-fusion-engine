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

## Adding New Connectors

To add a new Trino connector:

1. Create a new `.properties` file in this directory
2. Configure the connector according to Trino documentation
3. Restart Trino to load the new catalog
