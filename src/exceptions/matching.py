"""Schema matching-related exceptions."""

from src.exceptions.base import SchemaFusionError


class MatchingError(SchemaFusionError):
    """Raised when schema matching fails."""

    pass


class ColumnFetchError(MatchingError):
    """Raised when fetching column information fails."""

    pass

