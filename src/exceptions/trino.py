"""Trino-related exceptions."""

from src.exceptions.base import ConnectionError, QueryExecutionError


class TrinoConnectionError(ConnectionError):
    """Raised when Trino connection fails."""

    pass


class TrinoQueryError(QueryExecutionError):
    """Raised when a Trino query execution fails."""

    pass


class CatalogNotFoundError(QueryExecutionError):
    """Raised when a catalog is not found."""

    pass


class SchemaNotFoundError(QueryExecutionError):
    """Raised when a schema is not found."""

    pass


class TableNotFoundError(QueryExecutionError):
    """Raised when a table is not found."""

    pass

