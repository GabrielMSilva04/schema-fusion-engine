"""Authentication utilities for SchemaFusion API."""

import logging
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader

from src.core.infrastructure.config import settings

logger = logging.getLogger(__name__)

# API Key header name
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: Annotated[str | None, Security(api_key_header)] = None) -> str:
    """
    Verify API key from request header.

    This dependency function validates the API key provided in the X-API-Key header.
    If authentication is disabled, it returns immediately.
    If authentication is enabled but no key is provided, it raises 401.
    If an invalid key is provided, it raises 403.

    Args:
        api_key: API key from X-API-Key header (optional)

    Returns:
        API key if valid

    Raises:
        HTTPException: If API key is missing or invalid
    """
    # If authentication is disabled, allow all requests
    if not settings.api_key_enabled:
        logger.debug("API key authentication is disabled")
        return "disabled"

    # If no API key is provided, raise 401
    if not api_key:
        logger.warning("API key authentication failed: Missing API key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key. Provide X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    # Validate the API key
    if api_key != settings.api_key:
        logger.warning(
            f"API key authentication failed: Invalid API key (key length: {len(api_key)})"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    logger.debug("API key authentication successful")
    return api_key


# Dependency type alias for easier use in endpoints
APIKeyDep = Annotated[str, Depends(verify_api_key)]
