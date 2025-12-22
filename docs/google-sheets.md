# Google Sheets Connector Setup

This guide explains how to configure Trino's Google Sheets connector to query data from Google Sheets.

## Overview

Trino includes a Google Sheets connector (`gsheets`) that allows you to query Google Sheets as if they were database tables. This enables SchemaFusion to integrate Google Sheets as a data source.

## Prerequisites

1.  **Google Cloud Project** with Google Sheets API enabled
2.  **OAuth2 Credentials** (Service Account)
3.  **A Google Sheet** with data to query

## Step 1: Enable Google Sheets API

1.  Go to [Google Cloud Console](https://console.cloud.google.com/)
2.  Create or select a project
3.  Enable the **Google Sheets API**:
    *   Navigate to "APIs & Services" > "Library"
    *   Search for "Google Sheets API"
    *   Click "Enable"

## Step 2: Create Service Account & Credentials

1.  Go to: **APIs & Services** > **Credentials**
2.  Click: **Create Credentials** > **Service Account**
3.  Fill in the service account details (e.g., `schemafusion-gsheets`)
4.  Click **Create and Continue**, then **Done**.
5.  Click on the created service account.
6.  Go to the **Keys** tab, click **Add Key** > **Create new key**.
7.  Choose **JSON** format and click **Create**. A JSON file with credentials will be downloaded.

## Step 3: Configure Trino Connector

1.  **Place credentials file in Trino container:**

    ```bash
    # Copy credentials file to docker/trino/gsheets-credentials.json
    cp /path/to/your/credentials.json docker/trino/gsheets-credentials.json
    ```

2.  **Update `docker-compose.yml` to mount credentials:**

    ```yaml
    trino:
      volumes:
        - ./docker/trino:/etc/trino
        - ./docker/trino/gsheets-credentials.json:/etc/trino/gsheets-credentials.json:ro
    ```

3.  **Get the Service Account Email** from the JSON file:

    ```bash
    grep "client_email" docker/trino/gsheets-credentials.json
    ```

4.  **Share your Google Sheets** with the service account email, granting at least "Viewer" permissions.

## Step 4: Set Up the Metadata Sheet

The Trino Google Sheets connector requires a **metadata sheet** that maps table names to Google Sheet IDs.

1.  **Create a new Google Sheet** to serve as the metadata registry.
2.  **Add these column headers** in the first row: `table_name`, `sheet_id`, `sheet_name`, `owner`, `notes`.
3.  **For each Google Sheet you want to query, add a new row** with the corresponding information. The `sheet_id` can be extracted from the Google Sheet's URL.
4.  **Get the `sheet_id` of your metadata sheet** and share it with the service account email (as "Viewer").
5.  **Configure the connector** in `docker/trino/catalog/gsheets.properties`:

    ```properties
    connector.name=gsheets
    credentials-path=/etc/trino/gsheets-credentials.json
    metadata-sheet-id=YOUR_METADATA_SHEET_ID
    ```

## Step 5: Restart Trino and Verify

1.  **Restart the Trino container**:

    ```bash
    docker compose restart trino
    ```

2.  **Verify the setup**:

    ```sql
    -- List available tables (your sheets)
    SHOW TABLES FROM gsheets.default;

    -- Query a sheet
    SELECT * FROM gsheets.default.your_table_name;
    ```

## Security Considerations

*   **Never commit credentials files** to version control.
*   Use a dedicated service account with the principle of least privilege.
*   Regularly rotate your service account keys.

## Integration with SchemaFusion

Once configured, Google Sheets can be used in:

*   **Schema Discovery:** `GET /discovery/catalogs` will show the `gsheets` catalog.
*   **Schema Matching:** Match columns with other data sources.
*   **Fusion Views:** Create views combining Google Sheets data.
*   **Query Execution:** Query sheets directly via the `/fusion/query` endpoint.
