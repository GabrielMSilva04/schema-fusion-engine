# Google Sheets Metadata Sheet Setup

The Trino Google Sheets connector requires a **metadata sheet** that maps table names to Google Sheet IDs.

## Why Metadata Sheet?

Trino needs a way to know which Google Sheets are available and how to reference them. The metadata sheet acts as a registry of all queryable sheets.

## Step 1: Create Metadata Sheet

1. Create a new Google Sheet (or use an existing one)
2. Name it: `Trino Metadata` (or any name you prefer)
3. Add these column headers in row 1:
   ```
   Table Name | Sheet ID | Sheet Name | Owner | Notes
   ```

## Step 2: Add Your Sheets to Metadata

For each Google Sheet you want to query:

1. **Get the Sheet ID** from the URL:
   - Open your Google Sheet
   - Look at the URL: `https://docs.google.com/spreadsheets/d/SHEET_ID/edit`
   - Copy the `SHEET_ID` part (long string of letters/numbers)

2. **Add a row** in the metadata sheet:
   - **Table Name**: Name to use in Trino queries (e.g., `test`, `customers`, `sales`)
   - **Sheet ID**: The Sheet ID from the URL
   - **Sheet Name**: Name of the sheet (optional, for reference)
   - **Owner**: Owner email (optional)
   - **Notes**: Any notes (optional)

### Example Metadata Sheet

| Table Name | Sheet ID | Sheet Name | Owner | Notes |
|------------|----------|------------|-------|-------|
| test | 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms | test | user@example.com | Test sheet |
| customers | 1aBcD1234EfGh5678IjKlMnOpQrStUvWxYz | Customers | user@example.com | Customer data |

## Step 3: Share Metadata Sheet

1. Open the metadata sheet
2. Click **Share** button
3. Add service account email: `schemafusion-gsheets-845@schema-fusion.iam.gserviceaccount.com`
4. Grant **Viewer** or **Editor** permissions
5. Click **Send**

## Step 4: Get Metadata Sheet ID

1. Open the metadata sheet
2. Copy the Sheet ID from the URL:
   ```
   https://docs.google.com/spreadsheets/d/METADATA_SHEET_ID/edit
   ```

## Step 5: Configure Connector

Update `docker/trino/catalog/gsheets.properties`:

```properties
connector.name=gsheets
gsheets.credentials-path=/etc/trino/gsheets-credentials.json
gsheets.metadata-sheet-id=YOUR_METADATA_SHEET_ID_HERE
```

## Step 6: Restart Trino

```bash
docker compose restart trino
sleep 20  # Wait for Trino to start
```

## Step 7: Query Your Sheets

Now you can query sheets using the table names from the metadata:

```sql
-- List available tables
SHOW TABLES FROM gsheets.default;

-- Query your test sheet
SELECT * FROM gsheets.default.test;
```

## Troubleshooting

### Error: "Sheet expression not found for table"

- Verify the table name exists in the metadata sheet
- Check that the Sheet ID in metadata matches the actual sheet
- Ensure the metadata sheet is shared with the service account
- Verify `gsheets.metadata-sheet-id` is correctly configured

### Error: "Metadata sheet not found"

- Verify metadata sheet ID is correct
- Ensure metadata sheet is shared with service account
- Check credentials file path is correct

### Tables not showing up

- Check metadata sheet format (column headers must match)
- Verify all sheets listed in metadata are shared with service account
- Restart Trino after updating metadata sheet

## Example: Complete Setup

1. **Metadata Sheet URL:**
   ```
   https://docs.google.com/spreadsheets/d/1ABC123DEF456GHI789JKL/edit
   ```
   Metadata Sheet ID: `1ABC123DEF456GHI789JKL`

2. **Test Sheet URL:**
   ```
   https://docs.google.com/spreadsheets/d/1XYZ789ABC123DEF456GHI/edit
   ```
   Test Sheet ID: `1XYZ789ABC123DEF456GHI`

3. **Metadata Sheet Content:**
   ```
   Table Name | Sheet ID | Sheet Name
   test       | 1XYZ789ABC123DEF456GHI | test
   ```

4. **Configuration:**
   ```properties
   gsheets.metadata-sheet-id=1ABC123DEF456GHI789JKL
   ```

5. **Query:**
   ```sql
   SELECT * FROM gsheets.default.test;
   ```
