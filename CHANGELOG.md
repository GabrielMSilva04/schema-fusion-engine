# Changelog

All notable changes to SchemaFusion Engine will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.13.0] - 2025-12-12

### Added
- Instance-based schema matching (analyzes data content, not just column names)
  - Value overlap analysis (Jaccard similarity)
  - Distribution similarity (frequency-based)
  - Range similarity (for numeric columns)
  - Combined with schema-based matching (60% schema, 40% instance)
  - Configurable sample size (100-10000 values)
- Global schema persistence (FusionView model with CRUD operations)
  - FusionView database model for metadata storage
  - Automatic metadata persistence on view creation
  - API endpoints: `GET /fusion/global-schemas`, `GET /fusion/global-schemas/{view_name}`, `DELETE /fusion/global-schemas/{view_name}`
  - Full CRUD operations for global schema management

### Changed
- Schema matching now supports instance-based matching via `instance_based` parameter
- Match results include `match_type` field ("schema", "instance", or "combined")
- Documentation improvements (clarity, redundancy removal)
- Architecture diagram updated with all data sources
- Troubleshooting guide improvements
- Updated requirements analysis to mark all core features as complete (100% completion)

### Fixed
- Fixed Docker Buildx setup in release workflow (cache export support)

## [0.12.0] - 2025-12-12

### Added
- **Instance-based schema matching** - Match columns based on data content analysis
  - Value overlap analysis (Jaccard similarity)
  - Distribution similarity (frequency-based)
  - Range similarity (for numeric columns)
  - Combined with schema-based matching (60% schema, 40% instance)
  - Configurable sample size (100-10000 values)
- **Global schema persistence** - Persistent FusionView model
  - FusionView database model for metadata storage
  - Automatic metadata persistence on view creation
  - API endpoints: `GET /fusion/global-schemas`, `GET /fusion/global-schemas/{view_name}`, `DELETE /fusion/global-schemas/{view_name}`
  - Full CRUD operations for global schema management
- Multi-source fusion support (3+ sources) with N-way JOIN and UNION ALL
- Multi-source fusion API endpoint (`POST /fusion/create-multi-view`)
- Automatic join key detection for multi-source fusion
- Kafka connector support (Confluent Platform 7.6.0)
- Kafka and Zookeeper services in Docker Compose
- Kafka setup documentation (`docs/kafka-setup.md`)
- Google Sheets connector support (requires OAuth2 credentials)
- Google Sheets setup documentation
- Google Sheets connector configuration
- Enhanced environment configuration template (`env.example`)

### Changed
- Schema matching now supports instance-based matching via `instance_based` parameter
- Match results include `match_type` field ("schema", "instance", or "combined")
- Refactored `TYPE_COERCION_MAP` to `src/utils/type_converters.py` (removed duplication)
- Updated `fusion.py` to import `TYPE_COERCION_MAP` from utils
- Updated `fusion_multi_source.py` to import `TYPE_COERCION_MAP` from utils
- Streamlined PROJECT_ANALYSIS.md (removed redundant information)
- Updated requirements analysis to mark all core features as complete (100% completion)
- Improved documentation clarity and removed redundancy (146 lines reduced, 37% reduction)
- Updated architecture diagram to include all data sources (Kafka, Google Sheets, CSV)
- Simplified configuration and troubleshooting guides

### Fixed
- Removed code duplication for type coercion mapping

## [0.11.0] - 2025-12-12

### Added
- CSV support via PostgreSQL import (recommended approach)
- CSV import script (`scripts/import_csv_to_postgres.sh`)
- CSV data directory with example files (customers.csv, products.csv, sales.csv)
- CSV support options documentation (`docs/csv-support-options.md`)
- Trino cluster mode support with Docker Compose profiles (coordinator + workers)

### Changed
- Updated requirements analysis to reflect CSV support implementation
- Updated configuration documentation with CSV import instructions
- Updated README.md with CSV support information
- Removed invalid CSV connector configuration (Trino doesn't include native CSV connector)

### Fixed
- Trino startup issue caused by invalid CSV connector configuration

## [0.10.0] - 2025-12-12

### Added
- Cube.js integration with JWT authentication
- Cube.js API endpoints (health, meta, query)
- Multi-source fusion skeleton code (3+ sources support)
- Requirements analysis document comparing with EasyBDI 2.0
- Metrics explanation documentation
- Unified production-ready docker-compose.yml

### Changed
- Merged docker-compose.yml and docker-compose.prod.yml into unified file
- Cube.js UI enabled by default (CUBEJS_DEV_MODE=true)
- Updated PROJECT_ANALYSIS.md with assignment requirements and critical gaps
- Updated all documentation references to use unified docker-compose.yml

### Fixed
- Cube.js authentication with proper JWT token generation
- API_KEY default value in docker-compose.yml
- Container names standardized (removed -prod suffix)

## [0.9.0] - 2025-12-07

### Added
- Query timeout mechanism (configurable, default: 300s)
- Request size limiting middleware (default: 10MB)
- CORS configuration support
- Enhanced query validation with complexity limits
- Query whitelisting (SELECT-only by default)
- Configurable query complexity limits (JOINs, subqueries, UNIONs, tables, length)

### Changed
- Query validation now includes complexity analysis
- Query endpoint validates queries before execution when enhanced validation is enabled

## [0.8.0] - 2025-12-07

### Added
- API Key authentication
- Header-based authentication via `X-API-Key`
- Configurable authentication (can be enabled/disabled)

### Security
- All protected endpoints now require API key when enabled

## [0.7.0] - 2025-12-06

### Added
- Connection pooling for Trino connections
- Query result caching (LRU with TTL)
- Rate limiting middleware (per-IP token bucket)
- Prometheus metrics endpoint (`/metrics`)
- Structured logging (JSON/text format)
- CI/CD pipeline with GitHub Actions
- Docker support with multi-stage Dockerfile
- Dependabot for automated security updates

### Changed
- Improved error handling and logging
- Enhanced request tracking with request IDs

## [0.6.0] - 2025-12-06

### Added
- Type-aware schema matching
- Automatic join key detection
- Match result caching
- Batch matching across multiple tables
- View update functionality (`PUT /fusion/views/{view_name}`)

### Changed
- Matching engine now considers column types
- Improved matching accuracy with type compatibility checks

## [0.5.0] - 2025-12-06

### Added
- Type coercion for UNION ALL operations
- SQL validation before view creation
- Horizontal partitioning support improvements
- MongoDB ObjectId casting support

### Changed
- Fusion engine now handles type mismatches automatically

## [0.4.0] - 2025-12-06

### Added
- Complete API documentation
- Architecture documentation
- Deployment guide
- Troubleshooting guide
- Configuration guide
- Security guide

## [0.3.0] - 2025-12-06

### Added
- Pre-commit hooks (ruff, black, mypy)
- Code quality tools configuration
- Type checking with mypy

### Changed
- Code formatting standardized with black
- Linting with ruff

## [0.2.0] - 2025-12-06

### Added
- Query execution endpoint (`POST /fusion/query`)
- Basic test suite (36+ tests)
- Error handling improvements
- Logging enhancements

## [0.1.0] - 2025-12-04

### Added
- Initial release
- Schema discovery API
- Schema matching API
- Fusion view management API
- CLI interface
- Docker Compose setup for infrastructure

[Unreleased]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.9.0...HEAD
[0.9.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/releases/tag/v0.1.0
