"""Fusion-related exceptions."""

from src.exceptions.base import FusionError


class ViewCreationError(FusionError):
    """Raised when fusion view creation fails."""

    pass


class ViewUpdateError(FusionError):
    """Raised when fusion view update fails."""

    pass


class StarSchemaError(FusionError):
    """Raised when star schema operations fail."""

    pass

