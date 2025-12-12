"""Type definitions and protocols for SchemaFusion Engine.

This package contains type aliases, protocols, and type definitions used
throughout the application for better type safety and code clarity.
"""

from typing import Any, Protocol

# Type aliases for common data structures
SourceDefinition = dict[str, str]  # {"catalog": "...", "schema": "...", "table": "..."}
ColumnMapping = dict[str, Any]  # Column mapping structure
MatchResult = dict[str, Any]  # Schema matching result
FusionResult = dict[str, Any]  # Fusion view creation result

__all__ = [
    "SourceDefinition",
    "ColumnMapping",
    "MatchResult",
    "FusionResult",
]

