"""Custom exceptions for SchemaFusion Engine.

This package contains all custom exception classes used throughout the application.
"""

from src.exceptions.base import (
    SchemaFusionError,
    ValidationError,
    ConfigurationError,
    ConnectionError,
    QueryExecutionError,
    FusionError,
)

__all__ = [
    "SchemaFusionError",
    "ValidationError",
    "ConfigurationError",
    "ConnectionError",
    "QueryExecutionError",
    "FusionError",
]

