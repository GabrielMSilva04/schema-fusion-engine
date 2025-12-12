"""Type definitions and protocols for SchemaFusion Engine.

This package contains type aliases, protocols, and type definitions used
throughout the application for better type safety and code clarity.
"""

from typing import Any

# Source and table definitions
SourceDefinition = dict[str, str]  # {"catalog": "...", "schema": "...", "table": "..."}
TableReference = dict[str, str]  # Same as SourceDefinition, alias for clarity

# Column and schema types
ColumnMapping = dict[
    str, Any
]  # Column mapping structure: {"global": "...", "source_a": "...", "source_b": "..."}
ColumnTypeMap = dict[str, str]  # Mapping of column names to types: {"col_name": "VARCHAR"}
ColumnInfo = dict[str, Any]  # Column information from Trino: {"name": "...", "type": "..."}

# Matching and fusion types
MatchResult = dict[str, Any]  # Schema matching result
MatchPair = dict[
    str, Any
]  # Single match pair: {"source_col": "...", "target_col": "...", "confidence": 0.9}
FusionResult = dict[
    str, Any
]  # Fusion view creation result: {"status": "...", "message": "...", "sql": "..."}

# View and schema types
ViewDefinition = dict[str, Any]  # View definition structure
StarSchemaDefinition = dict[str, Any]  # Star schema definition

# Query and execution types
QueryResult = dict[str, Any]  # Query execution result
CatalogInfo = dict[str, Any]  # Catalog information
SchemaInfo = dict[str, Any]  # Schema information
TableInfo = dict[str, Any]  # Table information from Trino

__all__ = [
    # Source definitions
    "SourceDefinition",
    "TableReference",
    # Column types
    "ColumnMapping",
    "ColumnTypeMap",
    "ColumnInfo",
    # Matching and fusion
    "MatchResult",
    "MatchPair",
    "FusionResult",
    # View and schema
    "ViewDefinition",
    "StarSchemaDefinition",
    # Query types
    "QueryResult",
    "CatalogInfo",
    "SchemaInfo",
    "TableInfo",
]
