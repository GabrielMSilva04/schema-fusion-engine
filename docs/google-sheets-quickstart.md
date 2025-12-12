# Google Sheets Connector - Quick Start Guide

This is a quick guide to get Google Sheets connector working for testing.

## Prerequisites

- Google account
- Access to Google Cloud Console
- A Google Sheet to test with

## Quick Setup (5 minutes)

### 1. Enable Google Sheets API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create or select a project
3. Enable Google Sheets API:
   - Go to: **APIs & Services** > **Library**
   - Search: `Google Sheets API`
   - Click: **Enable**

### 2. Create Service Account

1. Go to: **APIs & Services** > **Credentials**
2. Click: **Create Credentials** > **Service Account**
3. Fill in:
   - **Service account name**: `schemafusion-test` (or any name)
   - Click: **Create and Continue**
   - Skip role assignment (click **Continue**)
   - Click: **Done**

### 3. Download Credentials

1. Click on the created service account
2. Go to: **Keys** tab
3. Click: **Add Key** > **Create new key**
4. Choose: **JSON**
5. Click: **Create** (file downloads automatically)

### 4. Copy Credentials to Project

```bash
# Copy the downloaded JSON file to the project
cp ~/Downloads/your-project-*.json docker/trino/gsheets-credentials.json
```

### 5. Get Service Account Email

```bash
# Extract the service account email from credentials
grep "client_email" docker/trino/gsheets-credentials.json
```

Copy the email address (e.g., `schemafusion-test@your-project.iam.gserviceaccount.com`)

### 6. Share Google Sheet

1. Open your Google Sheet (or [create a test sheet](https://sheets.google.com))
2. Click: **Share** button (top right)
3. Paste the service account email
4. Grant: **Viewer** permissions
5. Click: **Send**

### 7. Update Docker Compose

Edit `docker-compose.yml` and uncomment the credentials volume mount:

```yaml
trino:
  volumes:
    - ./docker/trino:/etc/trino
    - ./docker/trino/gsheets-credentials.json:/etc/trino/gsheets-credentials.json:ro
```

### 8. Restart Trino

```bash
docker compose restart trino
# Wait ~15 seconds for Trino to start
sleep 15
```

### 9. Test Connection

```bash
# Check if gsheets catalog is available
docker compose exec trino trino --execute "SHOW CATALOGS" | grep gsheets

# List schemas
docker compose exec trino trino --execute "SHOW SCHEMAS FROM gsheets"

# List tables (sheets)
docker compose exec trino trino --execute "SHOW TABLES FROM gsheets.default"

# Query a sheet (replace "Sheet1" with your sheet name)
docker compose exec trino trino --execute 'SELECT * FROM gsheets.default."Sheet1" LIMIT 5'
```

## Using the Setup Script

For an interactive setup, use the provided script:

```bash
./scripts/setup-google-sheets.sh
```

This script will guide you through all steps interactively.

## Troubleshooting

### Error: "No factory for connector 'gsheets'"

The connector should be available in Trino 478. Check Trino logs:

```bash
docker compose logs trino | grep -i gsheet
```

You should see: `Registering connector gsheets`

### Error: "Authentication failed"

- Verify credentials file path: `docker/trino/gsheets-credentials.json`
- Check file permissions: `ls -la docker/trino/gsheets-credentials.json`
- Ensure credentials file is mounted in docker-compose.yml
- Verify service account email has access to the Google Sheet

### Error: "Sheet not found"

- Verify sheet name is correct (case-sensitive)
- Sheet names with spaces or special characters must be quoted: `"My Sheet"`
- Ensure sheet is shared with service account email

### Check Trino Logs

```bash
docker compose logs trino | tail -50
```

## Example: Create Test Sheet

1. Go to [Google Sheets](https://sheets.google.com)
2. Create a new sheet
3. Add some test data:

| Name | Age | City |
|------|-----|------|
| Alice | 25 | New York |
| Bob | 30 | London |
| Charlie | 35 | Paris |

4. Name the sheet: `TestData`
5. Share with service account email
6. Query via Trino:

```sql
SELECT * FROM gsheets.default."TestData"
```

## Next Steps

Once working, you can:

1. **Use in Schema Discovery:**
   ```bash
   curl -X GET "http://localhost:8000/discovery/catalogs" \
     -H "X-API-Key: test-key-change-in-production"
   ```

2. **Create Fusion Views:**
   ```bash
   curl -X POST "http://localhost:8000/fusion/create-view" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: test-key-change-in-production" \
     -d '{
       "view_name": "sheets_postgres_fusion",
       "source_a": {"catalog": "gsheets", "schema": "default", "table": "Sheet1"},
       "source_b": {"catalog": "postgres", "schema": "public", "table": "customers"},
       "matches": [{"source_col": "id", "target_col": "customer_id", "confidence": 1.0}],
       "join_key_a": "id",
       "join_key_b": "customer_id"
     }'
   ```

3. **Query via API:**
   ```bash
   curl -X POST "http://localhost:8000/fusion/query" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: test-key-change-in-production" \
     -d '{"query": "SELECT * FROM gsheets.default.\"Sheet1\" LIMIT 10"}'
   ```

## Security Notes

- ✅ Credentials file is excluded from git (`.gitignore`)
- ⚠️ Never commit `gsheets-credentials.json` to version control
- ⚠️ Use different credentials for production
- ⚠️ Regularly rotate service account keys
