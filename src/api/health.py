"""Health check and version endpoints."""

import time
from datetime import UTC, datetime

from fastapi import APIRouter

router = APIRouter(tags=["health"])

# Track API start time
start_time = time.time()

# Version constant
VERSION = "0.16.0"


@router.get("/health")
async def health_check():
    """
    Health check endpoint.

    Returns API status, version, and uptime information.
    """
    uptime = time.time() - start_time
    return {
        "status": "healthy",
        "version": VERSION,
        "uptime_seconds": int(uptime),
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/version")
async def get_version():
    """
    Get API version.

    Returns the current API version number.
    """
    return {"version": VERSION}
