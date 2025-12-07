# Changelog

All notable changes to SchemaFusion Engine will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Redis-backed query cache for distributed caching
- Enhanced query validation with complexity limits
- Query timeout mechanism
- CORS configuration support
- Request size limits
- Cache invalidation endpoints
- Graceful shutdown handling
- Improved health checks with readiness/liveness probes
- Production Docker Compose configuration
- Enhanced API documentation with examples
- Custom Prometheus metrics for detailed monitoring
- Grafana dashboard templates for visualization
- AlertManager rules for automated alerting
- Release automation workflow (GitHub Actions)
- Automated version bumping and changelog generation

### Changed
- Query cache now supports both memory and Redis backends

### Fixed

### Security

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

