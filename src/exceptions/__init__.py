"""Custom exceptions for SchemaFusion Engine.

This package contains all custom exception classes used throughout the application.
"""

from src.exceptions.base import (
    ConfigurationError,
    ConnectionError,
    FusionError,
    QueryExecutionError,
    SchemaFusionError,
    ValidationError,
)
from src.exceptions.fusion import StarSchemaError, ViewCreationError, ViewUpdateError
from src.exceptions.matching import ColumnFetchError, MatchingError
from src.exceptions.trino import (
    CatalogNotFoundError,
    SchemaNotFoundError,
    TableNotFoundError,
    TrinoConnectionError,
    TrinoQueryError,
)

__all__ = [
    # Base exceptions
    "SchemaFusionError",
    "ValidationError",
    "ConfigurationError",
    "ConnectionError",
    "QueryExecutionError",
    "FusionError",
    # Fusion exceptions
    "ViewCreationError",
    "ViewUpdateError",
    "StarSchemaError",
    # Matching exceptions
    "MatchingError",
    "ColumnFetchError",
    # Trino exceptions
    "TrinoConnectionError",
    "TrinoQueryError",
    "CatalogNotFoundError",
    "SchemaNotFoundError",
    "TableNotFoundError",
]

