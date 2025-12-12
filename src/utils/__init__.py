"""Utility functions and helpers for SchemaFusion Engine.

This package contains common utility functions used across the application,
including validators, formatters, converters, and other helper functions.
"""

from src.utils.constants import ID_PATTERNS, TYPE_COMPATIBILITY
from src.utils.type_converters import (
    TYPE_COERCION_MAP,
    get_common_type,
    normalize_trino_type,
)

__all__ = [
    "ID_PATTERNS",
    "TYPE_COMPATIBILITY",
    "normalize_trino_type",
    "get_common_type",
    "TYPE_COERCION_MAP",
]
