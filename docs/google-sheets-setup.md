# Google Sheets Connector Setup

This guide explains how to configure Trino's Google Sheets connector to query data from Google Sheets.

## Overview

Trino includes a Google Sheets connector (`gsheets`) that allows you to query Google Sheets as if they were database tables. This enables SchemaFusion to integrate Google Sheets as a data source.

## Prerequisites

1. **Google Cloud Project** with Google Sheets API enabled
2. **OAuth2 Credentials** (Service Account or OAuth2 Client)
3. **Google Sheet** with data to query

## Step 1: Enable Google Sheets API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create or select a project
3. Enable the **Google Sheets API**:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Google Sheets API"
   - Click "Enable"

## Step 2: Create OAuth2 Credentials

### Option A: Service Account (Recommended for Server Applications)

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "Service Account"
3. Fill in the service account details
4. Click "Create and Continue"
5. Grant necessary roles (or skip for now)
6. Click "Done"
7. Click on the created service account
8. Go to "Keys" tab
9. Click "Add Key" > "Create new key"
10. Choose "JSON" format
11. Download the JSON key file

### Option B: OAuth2 Client (For User Data Access)

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. Choose "Desktop app" or "Web application"
4. Download the JSON credentials file

## Step 3: Share Google Sheet with Service Account

If using a Service Account:

1. Open your Google Sheet
2. Click "Share" button
3. Add the service account email (found in the JSON file as `client_email`)
4. Grant "Viewer" or "Editor" permissions
5. Click "Send"

## Step 4: Configure Trino Connector

1. **Place credentials file in Trino container:**

```bash
# Copy credentials file to docker/trino/gsheets-credentials.json
cp /path/to/your/credentials.json docker/trino/gsheets-credentials.json
```

2. **Update docker-compose.yml to mount credentials:**

```yaml
trino:
  volumes:
    - ./docker/trino:/etc/trino
    - ./docker/trino/gsheets-credentials.json:/etc/trino/gsheets-credentials.json:ro
```

3. **Configure connector** (`docker/trino/catalog/gsheets.properties`):

```properties
connector.name=gsheets
credentials-file=/etc/trino/gsheets-credentials.json
```

## Step 5: Restart Trino

```bash
docker compose restart trino
```

## Step 6: Query Google Sheets

After configuration, Google Sheets are accessible as tables:

```sql
-- List available sheets
SHOW SCHEMAS FROM gsheets;

-- List tables (sheets) in a schema
SHOW TABLES FROM gsheets.default;

-- Query a sheet
SELECT * FROM gsheets.default."Sheet1";
```

**Note:** Sheet names must be quoted if they contain special characters or spaces.

## Configuration Properties

| Property | Description | Required |
|----------|-------------|----------|
| `connector.name` | Must be `gsheets` | Yes |
| `credentials-file` | Path to OAuth2 credentials JSON file | Yes |
| `sheets.pattern` | Regex pattern to filter sheets (optional) | No |

## Example: Querying a Google Sheet

Assuming you have a Google Sheet with ID `1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms`:

```sql
-- Query the first sheet
SELECT * FROM gsheets.default."Sheet1";

-- Query with filters
SELECT * FROM gsheets.default."Sheet1"
WHERE column1 > 100;

-- Join with other data sources
SELECT
    gs.column1,
    pg.column2
FROM gsheets.default."Sheet1" gs
JOIN postgres.public.table1 pg ON gs.id = pg.id;
```

## Troubleshooting

### Error: "No factory for connector 'gsheets'"

The Google Sheets connector might not be included in your Trino image. Check Trino version and ensure it includes the `gsheets` connector plugin.

### Error: "Authentication failed"

- Verify credentials file path is correct
- Ensure credentials file is readable by Trino
- Check that service account has access to the Google Sheet
- Verify Google Sheets API is enabled in your Google Cloud project

### Error: "Sheet not found"

- Verify sheet name is correct (case-sensitive)
- Ensure sheet is shared with service account (if using service account)
- Check that sheet ID is correct

## Security Considerations

1. **Credentials File:**
   - Never commit credentials file to version control
   - Add `docker/trino/gsheets-credentials.json` to `.gitignore`
   - Use environment-specific credentials for production

2. **Permissions:**
   - Use Service Account with minimal required permissions
   - Only share necessary sheets with the service account
   - Regularly rotate credentials

3. **Network:**
   - Ensure Trino can access Google APIs (internet connection required)
   - Consider using VPC if in cloud environment

## Integration with SchemaFusion

Once configured, Google Sheets can be used in:

- **Schema Discovery:** `GET /discovery/catalogs` will show `gsheets` catalog
- **Schema Matching:** Match Google Sheets columns with other data sources
- **Fusion Views:** Create fusion views combining Google Sheets with PostgreSQL, MongoDB, etc.
- **Query Execution:** Query Google Sheets directly via `/fusion/query` endpoint

## Example: Fusion View with Google Sheets

```bash
curl -X POST "http://localhost:8000/fusion/create-view" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "view_name": "google_sales_fusion",
    "source_a": {"catalog": "gsheets", "schema": "default", "table": "SalesData"},
    "source_b": {"catalog": "postgres", "schema": "public", "table": "customers"},
    "matches": [
      {"source_col": "customer_id", "target_col": "id", "confidence": 1.0}
    ],
    "join_key_a": "customer_id",
    "join_key_b": "id"
  }'
```

## References

- [Trino Google Sheets Connector Documentation](https://trino.io/docs/current/connector/gsheets.html)
- [Google Sheets API Documentation](https://developers.google.com/sheets/api)
- [Google OAuth2 Documentation](https://developers.google.com/identity/protocols/oauth2)
