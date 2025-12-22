# SchemaFusion Architecture

This document describes the architecture of the SchemaFusion Engine, a middleware implementation of the EasyBDI 2.0 architecture for data virtualization and federation.

## System Overview

SchemaFusion provides a headless interface for orchestrating distributed queries across heterogeneous data sources using Trino as the query engine, now complemented by a web-based UI for enhanced user interaction.

## Architecture Diagram

```mermaid
graph TB
    subgraph "Presentation Layer"
        UI["Web UI<br/>(React/Vite)"]
    end

    subgraph "Client Layer"
        UI --> API
        API["FastAPI REST API<br/>:8000"]
        CLI[Typer CLI]
    end

    subgraph "SchemaFusion Middleware"
        API --> Discovery[Discovery API]
        API --> Matching[Schema Matching]
        API --> Fusion[Fusion Engine]
        API --> Query[Query Execution]
        API --> CubeJS[Cube.js API]

        CLI --> Discovery
        CLI --> Matching
        CLI --> Fusion
        CLI --> Query

        Discovery --> TrinoClient[Trino Client]
        Matching --> TrinoClient
        Fusion --> TrinoClient
        Query --> TrinoClient
        CubeJS --> TrinoClient

        Matching --> MatchEngine["Matching Engine<br/>Levenshtein & Instance-Based"]
        Fusion --> ViewGen[View Generator]
    end

    subgraph "Query Engine"
        TrinoClient --> Trino["Trino<br/>:8080"]
    end

    subgraph "Data Sources"
        Trino --> PG[("PostgreSQL<br/>:5432")]
        Trino --> Mongo[("MongoDB<br/>:27017")]
        Trino --> Kafka["Kafka<br/>:9092"]
        Trino --> GSheets["Google Sheets<br/>OAuth2"]
        Trino --> CSV["CSV Files<br/>via PostgreSQL"]
        Trino --> MySQL[("MySQL<br/>:3306")]
        Trino --> Redis[("Redis<br/>:6379")]
    end

    subgraph "Infrastructure"
        TrinoClient --> RedisCache["Redis<br/>:6379<br/>Query Cache"]
        Fusion --> FusionDB["SQLite DB<br/>Fusion Metadata"]
        MatchEngine --> InstanceData["Data Samples<br/>for Instance Matching"]
        FusionDB --> Trino
        InstanceData --> Trino
    end

    subgraph "Storage"
        ViewGen --> Views["Fusion Views<br/>memory.default"]
        Views --> Trino
    end

    style UI fill:#ADD8E6,stroke:#87CEEB,color:#000
    style API fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style CLI fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style Trino fill:#FF6B6B,stroke:#C92A2A,color:#fff
    style PG fill:#51CF66,stroke:#2F9E44,color:#fff
    style Mongo fill:#51CF66,stroke:#2F9E44,color:#fff
    style Kafka fill:#FFC300,stroke:#FF5733,color:#000
    style GSheets fill:#C70039,stroke:#900C3F,color:#fff
    style CSV fill:#DAF7A6,stroke:#FFC300,color:#000
    style MySQL fill:#1E90FF,stroke:#4682B4,color:#fff
    style Redis fill:#FFD43B,stroke:#F59F00,color:#000
    style RedisCache fill:#FFD43B,stroke:#F59F00,color:#000
    style FusionDB fill:#DDA0DD,stroke:#9370DB,color:#000
    style InstanceData fill:#98FB98,stroke:#3CB371,color:#000
```

## Component Description

### Presentation Layer

- **Web UI (React/Vite)**: A modern web interface for interactive data exploration, query building, schema matching, and fusion view management. It communicates with the FastAPI REST API.

### Client Layer

- **FastAPI REST API**: Headless REST interface providing endpoints for query execution, schema discovery, matching, fusion view management, and other operations.
- **Typer CLI**: Command-line interface for configuration management and operations, primarily used for scripting and advanced administration.

### SchemaFusion Middleware

- **Discovery API**: Enables exploration of available catalogs, schemas, and tables across connected data sources.
- **Schema Matching**: Automatically identifies relationships between columns using both **Levenshtein distance (schema-based)** and **data content analysis (instance-based)**.
- **Fusion Engine**: Generates and manages federated views that combine data from multiple sources, supporting both two-source and multi-source fusion (JOIN and UNION ALL).
- **Query Execution**: Executes SQL queries across federated data sources with result formatting, validation, caching, and timeout handling.
- **Cube.js API**: Optional integration for OLAP (Online Analytical Processing) capabilities on top of fusion views, providing pre-aggregations and analytical queries.
- **Trino Client**: An abstraction layer for robust and efficient interaction with the Trino query engine, including connection pooling.

### Query Engine

- **Trino**: A distributed SQL query engine that federates queries across heterogeneous data sources, acting as the backbone for data virtualization.

### Data Sources

- **PostgreSQL**: Relational database, also used for importing and accessing CSV files.
- **MongoDB**: NoSQL document database.
- **Kafka**: Streaming data source for real-time analytics.
- **Google Sheets**: Cloud-based spreadsheet data, accessed via OAuth2 authentication.
- **CSV Files**: Data from CSV files, typically imported into PostgreSQL or accessed via specialized Trino connectors if configured.
- **MySQL**: Relational database.
- **Redis**: In-memory data store, primarily used for caching.

### Infrastructure

- **Redis Query Cache**: Utilized by the Trino Client for caching query results and enhancing performance.
- **SQLite DB (Fusion Metadata)**: A local SQLite database used for persisting metadata related to fusion views and star schemas, ensuring their reusability and management across sessions.
- **Data Samples for Instance Matching**: Temporary storage or processing of data samples to facilitate instance-based schema matching.

### Storage

- **Fusion Views**: Virtual views stored in Trino's `memory.default` catalog (configurable), combining data from multiple sources without physically moving or duplicating data.

## Data Flow

1.  **User Interface Flow**: User interacts with UI → UI calls FastAPI → FastAPI processes request.
2.  **Query Flow**: UI/CLI → FastAPI → Trino Client → Trino → Data Sources → Results (back to UI/CLI).
3.  **Schema Matching**: UI/CLI → Matching API → Trino Client → Fetch Schemas/Data Samples → Matching Engine (Levenshtein & Instance-Based) → Matches (back to UI/CLI).
4.  **View Creation**: UI/CLI → Fusion API → View Generator → Trino (CREATE VIEW) → View Storage & Fusion Metadata DB.

## Request Flow (FastAPI)

```
HTTP Request (from UI or direct client)
  ↓
RequestIDMiddleware (adds request ID, logs request)
  ↓
RateLimitMiddleware (enforces request limits)
  ↓
RequestSizeLimitMiddleware (limits request payload size)
  ↓
CORSMiddleware (handles cross-origin requests)
  ↓
FastAPI Router (routes to discovery/matching/fusion/query/etc. endpoints)
  ↓
Authentication/Authorization (API Key or JWT validation)
  ↓
Core Service (e.g., QueryExecutor, Fusion Engine, Matching Engine)
  ↓
Trino Query Engine (via Trino Client)
  ↓
Data Sources (PostgreSQL, MongoDB, Kafka, Google Sheets, CSV, MySQL, Redis)
  ↓
Response (with request ID in headers, back to UI or client)
```

## API Version

**Current API Version**: `0.17.0`
