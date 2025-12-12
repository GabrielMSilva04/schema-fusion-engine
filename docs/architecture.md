# SchemaFusion Architecture

This document describes the architecture of the SchemaFusion Engine, a middleware implementation of the EasyBDI 2.0 architecture for data virtualization and federation.

## System Overview

SchemaFusion provides a headless interface for orchestrating distributed queries across heterogeneous data sources using Trino as the query engine.

## Architecture Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        API[FastAPI REST API<br/>:8000]
        CLI[Typer CLI]
    end

    subgraph "SchemaFusion Middleware"
        API --> Discovery[Discovery API]
        API --> Matching[Schema Matching]
        API --> Fusion[Fusion Engine]
        API --> Query[Query Execution]

        Discovery --> TrinoClient[Trino Client]
        Matching --> TrinoClient
        Fusion --> TrinoClient
        Query --> TrinoClient

        Matching --> MatchEngine[Matching Engine<br/>Levenshtein]
        Fusion --> ViewGen[View Generator]
    end

    subgraph "Query Engine"
        TrinoClient --> Trino[Trino<br/>:8080]
    end

    subgraph "Data Sources"
        Trino --> PG[(PostgreSQL<br/>:5432)]
        Trino --> Mongo[(MongoDB<br/>:27017)]
        Trino --> Kafka[Kafka<br/>:9092]
        Trino --> GSheets[Google Sheets<br/>OAuth2]
        Trino --> CSV[CSV Files<br/>via PostgreSQL]
    end

    subgraph "Infrastructure"
        Redis[(Redis<br/>:6379<br/>Cache)]
    end

    subgraph "Storage"
        ViewGen --> Views[Fusion Views<br/>memory.default]
        Views --> Trino
    end

    style API fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style CLI fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style Trino fill:#FF6B6B,stroke:#C92A2A,color:#fff
    style PG fill:#51CF66,stroke:#2F9E44,color:#fff
    style Mongo fill:#51CF66,stroke:#2F9E44,color:#fff
    style Redis fill:#FFD43B,stroke:#F59F00,color:#000
```

## Component Description

### Client Layer

- **FastAPI REST API**: Headless REST interface providing endpoints for query execution, schema discovery, matching, and fusion view management
- **Typer CLI**: Command-line interface for configuration management and operations

### SchemaFusion Middleware

- **Discovery API**: Enables exploration of available catalogs, schemas, and tables across data sources
- **Schema Matching**: Automatically identifies relationships between columns using Levenshtein distance algorithm
- **Fusion Engine**: Generates and manages federated views that combine data from multiple sources
- **Query Execution**: Executes SQL queries across federated data sources with result formatting
- **Trino Client**: Abstraction layer for interacting with Trino query engine

### Query Engine

- **Trino**: Distributed SQL query engine that federates queries across heterogeneous data sources

### Data Sources

- **PostgreSQL**: Relational database (also used for CSV import)
- **MongoDB**: NoSQL database
- **Kafka**: Streaming data source
- **Google Sheets**: Cloud-based spreadsheet data (requires OAuth2)
- **CSV Files**: Imported into PostgreSQL, accessed via PostgreSQL connector

### Infrastructure

- **Redis**: Caching layer for query results and distributed caching

### Storage

- **Fusion Views**: Virtual views stored in Trino's memory catalog, combining data from multiple sources

## Data Flow

1. **Query Flow**: Client → FastAPI → Trino Client → Trino → Data Sources → Results
2. **Schema Matching**: Client → Matching API → Trino Client → Fetch Schemas → Levenshtein Matching → Matches
3. **View Creation**: Client → Fusion API → View Generator → Trino → View Storage

## Request Flow

```
HTTP Request
  ↓
RequestIDMiddleware (adds request ID, logs request)
  ↓
FastAPI Router (discovery/matching/fusion/query)
  ↓
Core Service (matching/fusion/trino_client)
  ↓
Trino Query Engine
  ↓
Data Sources (PostgreSQL, MongoDB, Kafka, Google Sheets, CSV)
  ↓
Response (with request ID in headers)
```
