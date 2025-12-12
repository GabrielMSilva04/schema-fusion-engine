"""Base exception classes for SchemaFusion Engine."""


class SchemaFusionError(Exception):
    """Base exception for all SchemaFusion errors."""

    def __init__(self, message: str, details: dict | None = None):
        """Initialize SchemaFusion error.

        Args:
            message: Error message
            details: Optional dictionary with additional error details
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(SchemaFusionError):
    """Raised when validation fails."""

    pass


class ConfigurationError(SchemaFusionError):
    """Raised when configuration is invalid or missing."""

    pass


class ConnectionError(SchemaFusionError):
    """Raised when a connection to an external service fails."""

    pass


class QueryExecutionError(SchemaFusionError):
    """Raised when a query execution fails."""

    pass


class FusionError(SchemaFusionError):
    """Raised when fusion view creation or management fails."""

    pass

