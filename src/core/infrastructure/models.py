"""SQLAlchemy models for SchemaFusion metadata storage."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

Base = declarative_base()

# Constants
DEFAULT_DB_FILENAME = "schema_fusion.db"


class GlobalEntity(Base):  # type: ignore[misc, valid-type]
    """
    Represents a logical business entity that spans multiple data sources.

    Example: "Customer" entity that exists in both Postgres and MongoDB.
    """

    __tablename__ = "global_entities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )

    # Relationships
    fragments = relationship("DataFragment", back_populates="entity", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<GlobalEntity(id={self.id}, name='{self.name}')>"


class DataFragment(Base):  # type: ignore[misc, valid-type]
    """
    Represents a fragment of data that belongs to a global entity.

    Example: The "customers" table in Postgres is a fragment of the "Customer" entity.
    """

    __tablename__ = "data_fragments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    entity_id = Column(Integer, ForeignKey("global_entities.id"), nullable=False)
    catalog = Column(String(50), nullable=False)
    schema = Column(String(100), nullable=False)
    table = Column(String(100), nullable=False)
    column_map = Column(JSON, nullable=True)  # Maps local columns to global names
    join_keys = Column(JSON, nullable=True)  # Columns used for joining (e.g., ["id", "_id"])
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )

    # Relationships
    entity = relationship("GlobalEntity", back_populates="fragments")

    def __repr__(self) -> str:
        return (
            f"<DataFragment(id={self.id}, "
            f"catalog='{self.catalog}', schema='{self.schema}', table='{self.table}')>"
        )


class SchemaMatch(Base):  # type: ignore[misc, valid-type]
    """
    Stores schema matching results between two tables.

    Persists the results of the matching algorithm to avoid re-computation.
    """

    __tablename__ = "schema_matches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_catalog = Column(String(50), nullable=False)
    source_schema = Column(String(100), nullable=False)
    source_table = Column(String(100), nullable=False)
    target_catalog = Column(String(50), nullable=False)
    target_schema = Column(String(100), nullable=False)
    target_table = Column(String(100), nullable=False)
    matches = Column(JSON, nullable=False)  # List of match dictionaries
    threshold = Column(String(10), nullable=False)  # Confidence threshold used
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return (
            f"<SchemaMatch(id={self.id}, "
            f"source='{self.source_catalog}.{self.source_schema}.{self.source_table}', "
            f"target='{self.target_catalog}.{self.target_schema}.{self.target_table}')>"
        )


class FusionView(Base):  # type: ignore[misc, valid-type]
    """
    Stores fusion view metadata (global schema views).

    Persists fusion view definitions for global schema management.
    This aligns with EasyBDI's persistent global schema model.
    """

    __tablename__ = "fusion_views"

    id = Column(Integer, primary_key=True, autoincrement=True)
    view_name = Column(String(100), nullable=False, unique=True)
    description = Column(String(500), nullable=True)
    fusion_type = Column(String(20), nullable=False)  # "join" or "union"
    source_count = Column(Integer, nullable=False)  # 2 for dual-source, 3+ for multi-source
    sources = Column(JSON, nullable=False)  # List of source definitions
    matches = Column(JSON, nullable=False)  # Column mappings/matches
    join_keys = Column(JSON, nullable=True)  # Join keys (for JOIN fusion type)
    view_sql = Column(String(10000), nullable=False)  # Generated SQL
    view_catalog = Column(String(50), nullable=False)  # Catalog where view is created
    view_schema = Column(String(100), nullable=False)  # Schema where view is created
    enable_type_coercion = Column(String(5), nullable=False, default="true")  # "true" or "false"
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )

    def __repr__(self) -> str:
        return f"<FusionView(id={self.id}, view_name='{self.view_name}')>"


class StarSchema(Base):  # type: ignore[misc, valid-type]
    """
    Stores star schema metadata (facts and dimensions).

    Persists star schema definitions for OLAP-style queries.
    """

    __tablename__ = "star_schemas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(String(500), nullable=True)
    fact_table_def = Column(JSON, nullable=False)  # FactTableDefinition as JSON
    dimensions_def = Column(JSON, nullable=False)  # List[DimensionDefinition] as JSON
    fact_view_name = Column(String(100), nullable=False)  # Created fact view name
    dimension_view_names = Column(JSON, nullable=False)  # List of created dimension view names
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )

    def __repr__(self) -> str:
        return f"<StarSchema(id={self.id}, name='{self.name}')>"


# Database setup
def get_engine(db_path: str = DEFAULT_DB_FILENAME) -> Any:
    """
    Create SQLAlchemy engine for SQLite database.

    Args:
        db_path: Path to SQLite database file

    Returns:
        SQLAlchemy engine
    """
    return create_engine(f"sqlite:///{db_path}", echo=False)


def get_session(db_path: str = DEFAULT_DB_FILENAME) -> Any:
    """
    Create SQLAlchemy session.

    Args:
        db_path: Path to SQLite database file

    Returns:
        SQLAlchemy session
    """
    engine = get_engine(db_path)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


def init_db(db_path: str = DEFAULT_DB_FILENAME) -> None:
    """
    Initialize the database by creating all tables.

    Args:
        db_path: Path to SQLite database file
    """
    import logging

    logger = logging.getLogger(__name__)
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    logger.info(f"Database initialized at {db_path}")


# TODO: Add migration support (Alembic)
# TODO: Add database connection pooling
# TODO: Add support for PostgreSQL/other databases instead of SQLite
# TODO: Add indexes for performance
