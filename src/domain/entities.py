"""Domain entities for SchemaFusion Engine.

These represent core business concepts independent of infrastructure (API, database).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class GlobalEntity:
    """
    Represents a logical business entity that spans multiple data sources.

    This is a domain model - the business concept of an entity.
    The database model (core.models.GlobalEntity) is the persistence representation.

    Example: "Customer" entity that exists in both Postgres and MongoDB.
    """

    name: str
    description: str | None = None
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        """Validate entity after initialization."""
        if not self.name:
            raise ValueError("GlobalEntity name cannot be empty")


@dataclass
class DataFragment:
    """
    Represents a fragment of data that belongs to a global entity.

    This is a domain model - the business concept of a data fragment.
    The database model (core.models.DataFragment) is the persistence representation.

    Example: The "customers" table in Postgres is a fragment of the "Customer" entity.
    """

    catalog: str
    schema: str
    table: str
    entity_id: int | None = None
    column_map: dict[str, str] | None = None
    join_keys: list[str] | None = None
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        """Validate fragment after initialization."""
        if not all([self.catalog, self.schema, self.table]):
            raise ValueError("DataFragment must have catalog, schema, and table")

    @property
    def full_name(self) -> str:
        """Get full qualified name: catalog.schema.table."""
        return f"{self.catalog}.{self.schema}.{self.table}"


@dataclass
class SchemaMatch:
    """
    Represents a schema matching result between two tables.

    This is a domain model for matching results.
    """

    source_catalog: str
    source_schema: str
    source_table: str
    target_catalog: str
    target_schema: str
    target_table: str
    matches: list[dict[str, Any]]
    threshold: float
    id: int | None = None
    created_at: datetime | None = None

    def __post_init__(self) -> None:
        """Validate match after initialization."""
        if not (0.0 <= self.threshold <= 1.0):
            raise ValueError("Threshold must be between 0.0 and 1.0")

    @property
    def source_name(self) -> str:
        """Get source table full name."""
        return f"{self.source_catalog}.{self.source_schema}.{self.source_table}"

    @property
    def target_name(self) -> str:
        """Get target table full name."""
        return f"{self.target_catalog}.{self.target_schema}.{self.target_table}"

