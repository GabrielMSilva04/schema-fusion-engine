"""Cube.js integration endpoints for SchemaFusion."""

import logging
import time
from typing import Any

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.core.infrastructure.config import settings
from src.core.middleware.auth import APIKeyDep

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/cubejs", tags=["cubejs"])

# Cube.js configuration
CUBEJS_API_URL = "http://cubejs:4000"  # Internal Docker network
CUBEJS_PUBLIC_URL = (
    f"http://localhost:{settings.cubejs_port if hasattr(settings, 'cubejs_port') else 4000}"
)


def generate_cubejs_token() -> str:
    """
    Generate a JWT token for Cube.js authentication.

    Returns:
        JWT token string
    """
    secret = getattr(settings, "cubejs_api_secret", "your-secret-key-change-in-production")
    payload = {
        "iat": int(time.time()),
        "exp": int(time.time()) + 3600,  # Token expires in 1 hour
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    # jwt.encode returns str | bytes, but we ensure it's a string
    token_str: str
    if isinstance(token, bytes):
        token_str = token.decode("utf-8")
    else:
        token_str = token
    return token_str


def get_cubejs_headers() -> dict[str, str]:
    """
    Get headers for Cube.js API requests including authentication.

    Returns:
        Dictionary with headers including Authorization
    """
    token = generate_cubejs_token()
    return {
        "Content-Type": "application/json",
        "Authorization": token,
    }


def get_request_id(request: Request) -> str:
    """Extract request ID from request state."""
    return getattr(request.state, "request_id", "unknown")


@router.get("/health")
async def cubejs_health(api_key: APIKeyDep) -> dict[str, Any]:
    """
    Check Cube.js service health.

    Returns:
        Health status of Cube.js service
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # Try /readyz first, fallback to /healthcheck
            response = await client.get(f"{CUBEJS_API_URL}/readyz")
            if response.status_code == 200:
                health_data = response.json()
                # Cube.js /readyz may return {"health":"DOWN"} even when API works
                # Check if we can actually reach the API by testing meta endpoint
                if health_data.get("health") == "DOWN":
                    # API might still be functional, test with meta endpoint
                    meta_response = await client.get(
                        f"{CUBEJS_API_URL}/cubejs-api/v1/meta",
                        headers=get_cubejs_headers(),
                    )
                    if meta_response.status_code == 200:
                        return {
                            "status": "healthy",
                            "service": "cubejs",
                            "url": CUBEJS_API_URL,
                            "note": "API functional (Cube Store may be down, but API works)",
                        }
                return {
                    "status": "healthy",
                    "service": "cubejs",
                    "url": CUBEJS_API_URL,
                }
            else:
                # If /readyz fails, try meta endpoint as fallback
                meta_response = await client.get(
                    f"{CUBEJS_API_URL}/cubejs-api/v1/meta",
                    headers=get_cubejs_headers(),
                    timeout=5.0,
                )
                if meta_response.status_code == 200:
                    return {
                        "status": "healthy",
                        "service": "cubejs",
                        "url": CUBEJS_API_URL,
                        "note": "API functional (using meta endpoint as health check)",
                    }
                return {
                    "status": "unhealthy",
                    "service": "cubejs",
                    "url": CUBEJS_API_URL,
                    "status_code": response.status_code,
                }
    except Exception as exc:
        logger.warning(f"Cube.js health check failed: {exc}")
        return {
            "status": "unavailable",
            "service": "cubejs",
            "url": CUBEJS_API_URL,
            "error": str(exc),
        }


@router.post("/query")
async def cubejs_query(
    query: dict[str, Any],
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict[str, Any]:
    """
    Execute a Cube.js query.

    This endpoint proxies queries to Cube.js API.

    Args:
        query: Cube.js query object

    Returns:
        Query results from Cube.js

    Example:
        ```json
        {
            "measures": ["GlobalCustomers.count"],
            "dimensions": ["GlobalCustomers.email"],
            "timeDimensions": []
        }
        ```
    """
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Cube.js expects the query directly in the JSON body, not wrapped
            response = await client.post(
                f"{CUBEJS_API_URL}/cubejs-api/v1/load",
                json=query,  # Send query directly, not wrapped
                headers=get_cubejs_headers(),
            )
            response.raise_for_status()
            result: dict[str, Any] = response.json()
            return result
    except httpx.HTTPStatusError as exc:
        logger.error(f"Cube.js query failed: {exc.response.text}")
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"Cube.js query failed: {exc.response.text}",
        ) from exc
    except Exception as exc:
        logger.error(f"Cube.js query error: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cube.js query error: {str(exc)}",
        ) from exc


@router.get("/meta")
async def cubejs_meta(api_key: APIKeyDep) -> dict[str, Any]:
    """
    Get Cube.js metadata (available cubes, measures, dimensions).

    Returns:
        Cube.js metadata
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{CUBEJS_API_URL}/cubejs-api/v1/meta",
                headers=get_cubejs_headers(),
            )
            response.raise_for_status()
            result: dict[str, Any] = response.json()
            return result
    except Exception as exc:
        logger.error(f"Cube.js meta request failed: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cube.js meta request failed: {str(exc)}",
        ) from exc
