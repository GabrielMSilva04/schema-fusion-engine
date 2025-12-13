# Refactoring Analysis: Move Business Logic to Core Layer

**Branch:** `refactor/move-logic-to-core`
**Date:** 2024
**Status:** Analysis Phase

## Overview

This document analyzes the current architecture and identifies features that should be refactored to follow the same pattern as connectors: **business logic in core, thin wrappers in API/CLI**.

## Architecture Pattern

### ✅ Good Example: Connectors (Already Refactored)

```
src/core/infrastructure/connectors.py  → Business logic
src/api/connectors.py                  → Thin HTTP wrapper
src/cli/connectors.py                  → CLI commands using core
```

### Pattern to Follow

1. **Core Layer** (`src/core/`): Pure business logic, no HTTP/CLI dependencies
2. **API Layer** (`src/api/`): HTTP request/response handling, error translation
3. **CLI Layer** (`src/cli/`): Command-line interface using core functions

---

## Features to Refactor

### 1. Query Execution ⚠️ **HIGH PRIORITY**

**Current State:**
- **Location:** `src/api/query.py` (386 lines)
- **Business Logic in API:** ~200 lines of orchestration logic
- **CLI:** ❌ Missing

**What's in API that should be in Core:**
- Query validation orchestration
- Cache checking and setting
- Query execution with timeout handling
- Metrics recording
- Error handling and response formatting

**Proposed Refactoring:**

```python
# src/core/query/query_executor.py (NEW)
class QueryExecutor:
    def execute(
        self,
        query: str,
        catalog: str | None = None,
        schema: str | None = None,
        max_rows: int = 1000,
        timeout_seconds: float | None = None,
    ) -> QueryResult:
        """
        Execute a query with validation, caching, and timeout.
        Returns QueryResult with columns, rows, execution_time_ms, error.
        """
        # 1. Validate query
        # 2. Check cache
        # 3. Execute with timeout
        # 4. Record metrics
        # 5. Cache result
        # 6. Return formatted result
```

**Benefits:**
- Reusable by CLI
- Testable without HTTP layer
- Consistent behavior across API/CLI

**CLI Command to Add:**
```bash
schemafusion query "SELECT * FROM postgres.public.users" --catalog postgres --max-rows 100
```

---

### 2. Discovery ⚠️ **MEDIUM PRIORITY**

**Current State:**
- **Location:** `src/api/discovery.py` (246 lines)
- **Business Logic in API:** Minimal (just wraps `trino_client`)
- **CLI:** ❌ Missing

**What's in API:**
- HTTP error handling
- Logging
- Response formatting

**Proposed Refactoring:**

```python
# src/core/discovery/discovery.py (NEW)
def list_catalogs() -> list[str]:
    """List all available catalogs."""
    return trino_client.get_catalogs()

def list_schemas(catalog: str) -> list[str]:
    """List schemas in a catalog."""
    return trino_client.get_schemas(catalog)

def list_tables(catalog: str, schema: str) -> list[dict]:
    """List tables in a schema."""
    return trino_client.get_tables(catalog, schema)

def get_table_info(catalog: str, schema: str, table: str) -> dict:
    """Get detailed table information."""
    return trino_client.get_table_info(catalog, schema, table)
```

**Benefits:**
- Consistent discovery interface
- CLI can browse data sources
- Easier testing

**CLI Commands to Add:**
```bash
schemafusion discover catalogs
schemafusion discover schemas postgres
schemafusion discover tables postgres public
schemafusion discover table postgres public users
```

---

### 3. Cache Management ⚠️ **LOW PRIORITY**

**Current State:**
- **Location:** `src/api/cache.py` (290 lines)
- **Business Logic in API:** Minimal (wraps `query_cache`)
- **CLI:** ❌ Missing

**What's in API:**
- HTTP error handling
- Response formatting

**Proposed Refactoring:**

```python
# src/core/query/cache_manager.py (NEW)
def clear_cache() -> dict:
    """Clear all cached queries."""
    if not query_cache:
        raise ValueError("Cache is not enabled")
    query_cache.clear()
    return {"status": "success", "message": "Cache cleared"}

def get_cache_stats() -> dict:
    """Get cache statistics."""
    if not query_cache:
        raise ValueError("Cache is not enabled")
    return query_cache.stats()

def invalidate_cache_pattern(catalog: str | None = None, schema: str | None = None) -> dict:
    """Invalidate cache by pattern."""
    # Implementation
```

**CLI Commands to Add:**
```bash
schemafusion cache clear
schemafusion cache stats
schemafusion cache invalidate --catalog postgres --schema public
```

---

### 4. Star Schema ✅ **ALREADY GOOD**

**Current State:**
- **Location:** `src/api/star_schema.py` (246 lines)
- **Business Logic:** ✅ Already in `src/core/fusion/star_schema.py`
- **CLI:** ❌ Missing

**Status:** API is already a thin wrapper. Just need to add CLI commands.

**CLI Commands to Add:**
```bash
schemafusion star-schema create <name> --file definition.json
schemafusion star-schema list
schemafusion star-schema show <name>
schemafusion star-schema query <name> --measures total_sales --dimensions customer_name
schemafusion star-schema delete <name>
```

---

### 5. Fusion View Management ⚠️ **MEDIUM PRIORITY**

**Current State:**
- **Location:** `src/api/fusion.py` (858 lines)
- **Business Logic:** ✅ Mostly in core (`fusion.py`, `fusion_multi_source.py`, `fusion_persistence.py`)
- **CLI:** ⚠️ Partial (only `fuse` command)

**What's Missing in CLI:**
- List views: `GET /fusion/views`
- Delete view: `DELETE /fusion/views/{view_name}`
- Update view: `PUT /fusion/views/{view_name}`
- Multi-source fusion: `POST /fusion/create-multi-view`
- Global schemas: `GET /fusion/global-schemas`

**Proposed CLI Commands:**
```bash
schemafusion fusion list
schemafusion fusion show <view_name>
schemafusion fusion delete <view_name>
schemafusion fusion update <view_name> --file view.json
schemafusion fusion create-multi <view_name> --sources sources.json
schemafusion fusion global-schemas list
schemafusion fusion global-schemas show <name>
schemafusion fusion global-schemas delete <name>
```

---

### 6. Matching ⚠️ **LOW PRIORITY**

**Current State:**
- **Location:** `src/api/matching.py` (295 lines)
- **Business Logic:** ✅ Already in core (`matching.py`, `instance_matching.py`)
- **CLI:** ⚠️ Partial (only basic `match` command)

**What's Missing in CLI:**
- Batch matching: `POST /match/batch`
- Cache management: `DELETE /match/cache`

**Proposed CLI Commands:**
```bash
schemafusion match batch --file batch_requests.json
schemafusion match cache clear
```

---

## Summary Table

| Feature | Core Logic | API Status | CLI Status | Priority | Effort |
|---------|-----------|------------|------------|----------|--------|
| **Connectors** | ✅ `connectors.py` | ✅ Thin wrapper | ✅ Complete | ✅ Done | - |
| **Query Execution** | ❌ In API | ⚠️ Thick (200+ lines) | ❌ Missing | 🔴 High | Medium |
| **Discovery** | ⚠️ Direct `trino_client` | ✅ Thin wrapper | ❌ Missing | 🟡 Medium | Low |
| **Cache Management** | ⚠️ Direct `query_cache` | ✅ Thin wrapper | ❌ Missing | 🟢 Low | Low |
| **Star Schema** | ✅ `star_schema.py` | ✅ Thin wrapper | ❌ Missing | 🟡 Medium | Low |
| **Fusion Views** | ✅ Core modules | ✅ Thin wrapper | ⚠️ Partial | 🟡 Medium | Medium |
| **Matching** | ✅ Core modules | ✅ Thin wrapper | ⚠️ Partial | 🟢 Low | Low |

---

## Refactoring Plan

### Phase 1: Query Execution (High Priority)
1. Create `src/core/query/query_executor.py`
2. Move orchestration logic from `src/api/query.py`
3. Update `src/api/query.py` to use `QueryExecutor`
4. Add `src/cli/query.py` with query command
5. Test both API and CLI

### Phase 2: Discovery (Medium Priority)
1. Create `src/core/discovery/discovery.py`
2. Update `src/api/discovery.py` to use core functions
3. Add `src/cli/discovery.py` with discovery commands
4. Test both API and CLI

### Phase 3: Missing CLI Commands (Medium Priority)
1. Add star schema CLI commands
2. Add fusion view management CLI commands
3. Add cache management CLI commands
4. Add missing matching CLI commands

### Phase 4: Cleanup (Low Priority)
1. Review all API endpoints for remaining business logic
2. Ensure consistent error handling
3. Update documentation

---

## Benefits of Refactoring

1. **Reusability:** Core functions can be used by API, CLI, and future UI
2. **Testability:** Business logic can be unit tested without HTTP/CLI dependencies
3. **Consistency:** Same behavior across all interfaces
4. **Maintainability:** Changes in one place affect all interfaces
5. **CLI Completeness:** Users can perform all operations via CLI

---

## Testing Strategy

For each refactored feature:
1. **Unit Tests:** Test core functions directly
2. **Integration Tests:** Test API endpoints still work
3. **CLI Tests:** Test new CLI commands
4. **End-to-End:** Test complete workflows via both API and CLI

---

## Notes

- Keep API endpoints unchanged (backward compatibility)
- CLI commands should match API functionality
- Error messages should be consistent across interfaces
- Logging should be in core layer, not API/CLI layers
