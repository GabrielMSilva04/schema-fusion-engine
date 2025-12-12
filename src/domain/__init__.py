"""Domain models for SchemaFusion Engine.

This package contains domain models that represent core business entities,
separate from API models (request/response) and database models (ORM).

Domain models represent the core business logic and are independent of
infrastructure concerns (API, database, etc.).
"""

from src.domain.entities import DataFragment, GlobalEntity, SchemaMatch

__all__ = [
    "GlobalEntity",
    "DataFragment",
    "SchemaMatch",
]

