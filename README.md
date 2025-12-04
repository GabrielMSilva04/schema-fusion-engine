# SchemaFusion Engine

A middleware implementation of the **EasyBDI 2.0** architecture, focusing on Data Virtualization and Federation. SchemaFusion provides a headless interface for orchestrating distributed queries across heterogeneous data sources using Trino as the query engine.

## Architecture

SchemaFusion acts as a middleware layer that:

- **Federates** queries across multiple data sources (PostgreSQL, MongoDB, etc.)
- **Virtualizes** data access through Trino's distributed query engine
- **Orchestrates** query planning and execution via Python-based FastAPI middleware
- **Manages** configuration through a Typer-based CLI

## Components

### Infrastructure (Docker)

The project uses Docker Compose to orchestrate:

- **Trino** (port 8080): Distributed query engine
- **PostgreSQL** (port 5432): Relational data source (Vertical Partition A)
- **MongoDB** (port 27017): NoSQL data source (Vertical Partition B)
- **Redis** (port 6379): Caching layer (for future Cube.js integration)

### Middleware (Python)

- **FastAPI Application** (`src/main.py`): Headless REST API interface
- **Typer CLI** (`src/cli.py`): Configuration management interface
- **Verification Script** (`scripts/check_fusion.py`): Validates Trino connectivity and catalog visibility

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.10+
- pip

### Setup

1. **Start the infrastructure:**

   ```bash
   docker compose -f docker/docker-compose.yml up -d
   ```

2. **Install Python dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Verify connectivity:**

   ```bash
   python scripts/check_fusion.py
   ```

   This script connects to Trino and runs `SHOW CATALOGS` to verify that both PostgreSQL and MongoDB catalogs are visible.

4. **Start the FastAPI server:**

   ```bash
   uvicorn src.main:app --reload
   ```

   The API will be available at `http://localhost:8000`

5. **Use the CLI:**

   ```bash
   python -m src.cli check
   python -m src.cli version
   ```

## Project Structure

```
schema-fusion-engine/
├── docker/
│   ├── docker-compose.yml      # Infrastructure orchestration
│   └── trino/
│       ├── postgres.properties # Trino PostgreSQL connector config
│       └── mongo.properties    # Trino MongoDB connector config
├── src/
│   ├── main.py                 # FastAPI headless API
│   ├── cli.py                  # Typer CLI configuration manager
│   ├── api/                    # API modules (future)
│   ├── cli/                    # CLI modules (future)
│   └── core/                   # Core business logic (future)
├── scripts/
│   └── check_fusion.py         # Trino connectivity verification
├── tests/                      # Test suite (future)
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Configuration

### Trino Connectors

Trino connectors are configured in `docker/trino/`:

- **PostgreSQL**: Connects to `postgres:5432` using JDBC
- **MongoDB**: Connects to `mongo:27017` using MongoDB native protocol

### Environment Variables

Create a `.env` file (see `.env.example`) for local configuration overrides.

## Development

### Running Tests

```bash
# Placeholder for future test suite
pytest tests/
```

### Code Quality

```bash
# Placeholder for future linting/formatting
ruff check src/
black src/
```

## License

See [LICENSE](LICENSE) file for details.

## Contributing

This is a research/educational project implementing the EasyBDI 2.0 architecture. Contributions welcome!

## References

- [Trino Documentation](https://trino.io/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [EasyBDI 2.0 Architecture](https://github.com/easybdi/easybdi)

