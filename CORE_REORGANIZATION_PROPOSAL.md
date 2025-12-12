# Core Module Reorganization Proposal

## Current State
- 19 files in `src/core/` (flat structure)
- Mix of business logic, infrastructure, middleware, and monitoring

## Proposed Structure

### Option 1: Organize by Functional Area (Recommended)
```
src/core/
├── fusion/              # Fusion engine logic
│   ├── __init__.py
│   ├── fusion.py
│   ├── fusion_multi_source.py
│   └── star_schema.py
├── matching/            # Schema matching logic
│   ├── __init__.py
│   └── matching.py
├── query/               # Query execution and validation
│   ├── __init__.py
│   ├── trino_client.py
│   ├── query_validation.py
│   ├── query_cache.py
│   └── redis_cache.py
├── infrastructure/      # Infrastructure concerns
│   ├── __init__.py
│   ├── config.py
│   ├── connection_pool.py
│   └── models.py
├── middleware/          # HTTP middleware
│   ├── __init__.py
│   ├── middleware.py
│   ├── auth.py
│   ├── rate_limit.py
│   └── request_limit.py
└── monitoring/          # Monitoring and observability
    ├── __init__.py
    ├── metrics.py
    ├── health_check.py
    └── logging_config.py
```

### Option 2: Keep Infrastructure Separate
Move infrastructure/middleware/monitoring to top-level:
```
src/
├── core/                # Business logic only
│   ├── fusion/
│   ├── matching/
│   └── query/
├── infrastructure/      # Infrastructure (NEW)
│   ├── config.py
│   ├── connection_pool.py
│   └── models.py
├── middleware/          # HTTP middleware (NEW)
│   ├── middleware.py
│   ├── auth.py
│   ├── rate_limit.py
│   └── request_limit.py
└── monitoring/          # Monitoring (NEW)
    ├── metrics.py
    ├── health_check.py
    └── logging_config.py
```

## Recommendation: Option 1
- Keeps related code together
- Clear separation of concerns within core
- Easier to navigate
- Maintains backward compatibility with imports

