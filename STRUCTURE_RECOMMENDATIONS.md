# Recommended Folder Structure for SchemaFusion Engine

Based on Python best practices for 2025, here are the recommended folders:

## Current Structure ✅
```
src/
├── api/          # API endpoints (FastAPI routers)
├── core/          # Core business logic
├── cli/           # CLI commands (Typer)
└── models/        # (moved to api/models/)
```

## Recommended Additions 📁

### 1. `src/utils/` ✅ CREATED
**Purpose**: Common utility functions, helpers, validators, formatters
**Examples**:
- `validators.py` - Input validation functions
- `formatters.py` - Data formatting utilities
- `converters.py` - Type conversion helpers
- `helpers.py` - General helper functions

### 2. `src/exceptions/` ✅ CREATED
**Purpose**: Custom exception classes
**Examples**:
- `base.py` - Base exception classes
- `validation.py` - Validation-specific exceptions
- `fusion.py` - Fusion-related exceptions
- `query.py` - Query execution exceptions

### 3. `src/types/` ✅ CREATED
**Purpose**: Type definitions, protocols, type aliases
**Examples**:
- `protocols.py` - Protocol definitions
- `aliases.py` - Type aliases
- `enums.py` - Enum classes

### 4. `src/domain/` ✅ CREATED
**Purpose**: Domain models (business entities)
**Examples**:
- `entities.py` - Core business entities
- `value_objects.py` - Value objects
- `services.py` - Domain services (optional)

### 5. `src/repositories/` (Optional)
**Purpose**: Data access layer (if using repository pattern)
**When to use**: If you want to abstract database access

### 6. `src/services/` (Optional)
**Purpose**: Service layer for complex business logic orchestration
**When to use**: If core/ becomes too large or you need service orchestration

## Best Practices Applied

1. **Separation of Concerns**:
   - `api/` - HTTP/API layer
   - `core/` - Business logic
   - `domain/` - Domain models
   - `utils/` - Utilities
   - `exceptions/` - Error handling

2. **Type Safety**:
   - `types/` - Centralized type definitions
   - Type aliases for common structures

3. **Error Handling**:
   - Custom exceptions hierarchy
   - Consistent error handling

4. **Maintainability**:
   - Clear folder structure
   - Easy to navigate
   - Scalable architecture

## Migration Notes

- Utility functions scattered in `core/` can be moved to `src/utils/`
- Custom exceptions can be moved to `src/exceptions/`
- Type definitions can be centralized in `src/types/`
- Domain models can be separated from API/database models

