# Changelog

All notable changes to SchemaFusion Engine will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.15.0] - 2025-12-14

### Added
- **Web UI implementation** - Modern React-based user interface
  - Vite + React 19 + TypeScript 5.9 setup
  - Tailwind CSS 4 with shadcn/ui color system
  - Dark mode with neutral theme and purple accents matching logo
  - Sidebar navigation with 8 feature pages
  - Hot module replacement (HMR) for instant updates in dev mode
- **Dashboard page** - Fully functional with real-time monitoring
  - System health status with auto-refresh
  - Active connectors count
  - Fusion views count
  - Total queries and cache hit rate statistics
  - Cache statistics (hits, misses, size)
  - Loading states and skeleton animations
- **React Query integration** - Type-safe API data fetching
  - TanStack Query hooks for all API endpoints
  - Automatic caching and refetching
  - Loading and error states management
- **UI infrastructure**
  - Docker dev mode with `Dockerfile.dev` for hot reload
  - Volume mounting for instant file updates
  - NotImplemented component for feature placeholders
  - Reusable StatCard component
  - TypeScript type definitions for API responses
  - Path aliases for clean imports (`@/components`, `@/api`, etc.)
- **Development workflow**
  - `UI_MODE=dev` for development with hot reload
  - `UI_MODE=prod` for optimized production builds
  - `UI_DOCKERFILE` environment variable for Dockerfile selection
  - PostCSS and Tailwind CSS configuration
  - Shadcn/ui component system integration

### Changed
- Updated Docker Compose for UI service with dev/prod modes
- Enhanced env.example with UI configuration options
- Logo integration in sidebar and HTML
- Color scheme adjusted to match project branding (purple accents)

## [0.14.0] - 2025-12-13

### Added
- **Core layer refactoring** - Centralized business logic for reuse across API and CLI
  - `src/core/infrastructure/connectors.py` - Connector management logic
  - `src/core/query/query_executor.py` - Query execution orchestration
  - `src/core/discovery/discovery.py` - Schema discovery functions
  - `src/core/fusion/view_management.py` - Trino view management
  - `src/core/query/query_validation.py` - Query validation utilities
- **MySQL connector support** - Trino MySQL connector configuration
  - MySQL service in Docker Compose
  - MySQL connector properties template
  - Environment variables for MySQL configuration
- **Redis connector support** - Trino Redis connector configuration
  - Redis connector properties template
  - Environment variables for Redis configuration
- **Complete CLI coverage** - All API features now available via CLI
  - `schemafusion connectors` - Connector management commands
  - `schemafusion query execute` - Query execution
  - `schemafusion discover` - Schema discovery commands
  - `schemafusion star-schema` - Star schema management
  - `schemafusion cache` - Cache management
  - `schemafusion fusion` - Extended fusion view commands (list, show, delete, update, global-schemas)
  - `schemafusion matching batch` - Batch matching
  - `schemafusion matching cache` - Match cache management
- **UI implementation guides** - Comprehensive documentation for adding web UI
  - UI implementation guide with architecture overview
  - Technology stack recommendation (Vite + React + TypeScript + Tailwind + shadcn/ui)
  - API endpoints summary for UI integration
  - Docker integration guide
- **Cube.js integration documentation** - Complete integration guide
  - Architecture overview
  - Configuration instructions
  - API endpoint documentation
  - Troubleshooting guide
  - Cube.js vs direct queries comparison guide

### Changed
- **API refactoring** - API layer now uses core modules instead of direct client access
  - `src/api/connectors.py` - Thin wrapper around core connector functions
  - `src/api/query.py` - Uses `QueryExecutor` from core layer
  - `src/api/discovery.py` - Uses discovery functions from core layer
  - `src/api/fusion.py` - Uses view management from core layer
- **Code organization** - Improved modularity and testability
  - Business logic separated from API/CLI layers
  - Core modules are reusable and testable independently
  - Reduced code duplication across API and CLI
- **Cube.js configuration** - Fixed cache driver configuration
  - Changed `CUBEJS_CACHE_AND_QUEUE_DRIVER` from `redis` to `cubestore`
  - Removed unsupported `CUBEJS_REDIS_URL` configuration
- **Test updates** - Tests updated to work with refactored architecture
  - Fusion tests now patch core layer functions
  - Query tests use `AsyncMock` for async query executor
  - All tests properly mock core layer instead of direct client access

### Fixed
- Test failures after refactoring (11 failing tests)
- Type errors in test mocks (tuple vs list for QueryResult rows)
- Circular import between `fusion.py` and `query_executor.py` (moved `validate_sql` to separate module)
- Code duplication (`get_request_id` centralized in `src/api/utils.py`)
- Cube.js configuration error (unsupported Redis cache driver)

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

[Unreleased]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.14.0...HEAD
[0.14.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.13.0...v0.14.0
[0.9.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/GabrielMSilva04/schema-fusion-engine/releases/tag/v0.1.0
