"""System endpoints for SchemaFusion API."""

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, status

from src.core.infrastructure.config import settings
from src.core.monitoring.health_check import check_all, check_trino
from src.core.query.query_cache import query_cache
from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/system", tags=["system"])

# Track API start time for uptime calculation
START_TIME = time.time()
VERSION = "0.16.0"


@router.get(
    "/info",
    summary="System information",
    description="Get system version, status, and uptime information.",
    responses={
        200: {
            "description": "System information",
            "content": {
                "application/json": {
                    "example": {
                        "application_version": "0.16.0",
                        "api_version": "0.16.0",
                        "status": "healthy",
                        "uptime_seconds": 3600,
                    }
                }
            },
        }
    },
)
async def system_info() -> dict[str, Any]:
    """
    Get system information.

    Returns version, status, and uptime information.
    Used by the frontend About tab.

    Returns:
        Dictionary with system information
    """
    uptime = int(time.time() - START_TIME)
    return {
        "application_version": VERSION,
        "api_version": VERSION,
        "status": "healthy",
        "uptime_seconds": uptime,
    }


@router.get(
    "/health",
    summary="Liveness probe",
    description="Simple health check to verify the API is running. Always returns 200 if the service is up.",
    responses={
        200: {
            "description": "Service is alive",
            "content": {
                "application/json": {"example": {"status": "ok", "service": "schemafusion-api"}}
            },
        }
    },
)
async def health() -> dict[str, str]:
    """
    Liveness probe endpoint.

    This endpoint always returns 200 if the service is running.
    Used by Kubernetes/Docker to check if the container is alive.

    Returns:
        Simple status response
    """
    return {"status": "ok", "service": "schemafusion-api"}


@router.get(
    "/ready",
    summary="Readiness probe",
    description="Readiness check that verifies critical dependencies (Trino) are available.",
    responses={
        200: {
            "description": "Service is ready to accept requests",
            "content": {
                "application/json": {
                    "example": {
                        "status": "ready",
                        "service": "schemafusion-api",
                        "dependencies": {"trino": "ok"},
                    }
                }
            },
        },
        503: {
            "description": "Service is not ready (dependencies unavailable)",
            "content": {
                "application/json": {
                    "example": {
                        "status": "not_ready",
                        "service": "schemafusion-api",
                        "dependencies": {"trino": "unavailable"},
                    }
                }
            },
        },
    },
)
async def ready() -> dict[str, Any]:
    """
    Readiness probe endpoint.

    Checks if critical dependencies (Trino) are available.
    Returns 503 if dependencies are unavailable.

    Returns:
        Readiness status with dependency checks

    Raises:
        HTTPException: 503 if service is not ready
    """
    # Check critical dependency (Trino)
    trino_healthy, trino_msg = check_trino()

    dependencies = {
        "trino": "ok" if trino_healthy else "unavailable",
    }

    if not trino_healthy:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "not_ready",
                "service": "schemafusion-api",
                "dependencies": dependencies,
                "message": trino_msg,
            },
        )

    return {
        "status": "ready",
        "service": "schemafusion-api",
        "dependencies": dependencies,
    }


@router.get(
    "/health/detailed",
    summary="Detailed health check",
    description="Comprehensive health check of all services and dependencies.",
    responses={
        200: {
            "description": "Health status of all services",
            "content": {
                "application/json": {
                    "example": {
                        "overall": {"healthy": True, "check_duration_ms": 45.2},
                        "trino": {"healthy": True, "message": "Trino connected"},
                        "postgres": {"healthy": True, "message": "PostgreSQL connected"},
                        "mongodb": {"healthy": True, "message": "MongoDB connected"},
                        "redis": {"healthy": True, "message": "Redis connected"},
                    }
                }
            },
        }
    },
)
async def health_detailed() -> dict[str, Any]:
    """
    Detailed health check endpoint.

    Checks all service dependencies (Trino, PostgreSQL, MongoDB, Redis).
    Returns detailed status for each service.

    Returns:
        Detailed health status of all services
    """
    return check_all()


@router.get(
    "/stats",
    summary="System statistics",
    description="Get system statistics including cache, connection pool, and configuration.",
    responses={
        200: {
            "description": "System statistics",
            "content": {
                "application/json": {
                    "example": {
                        "service": "schemafusion-api",
                        "version": "0.16.0",
                        "connection_pool": {
                            "pool_size": 5,
                            "available": 3,
                            "created": 10,
                        },
                        "query_cache": {
                            "backend": "memory",
                            "size": 42,
                            "hits": 150,
                            "misses": 50,
                            "hit_rate": 75.0,
                        },
                        "config": {
                            "rate_limit_enabled": True,
                            "rate_limit_per_minute": 60,
                            "query_cache_enabled": True,
                        },
                    }
                }
            },
        }
    },
)
async def stats() -> dict[str, Any]:
    """
    Get system statistics.

    Returns statistics about:
    - Connection pool (size, available, created)
    - Query cache (backend, size, hits, misses, hit rate)
    - Configuration (rate limiting, caching settings)

    Returns:
        Dictionary with system statistics
    """
    stats_data: dict[str, Any] = {
        "service": "schemafusion-api",
        "version": "0.16.0",
    }

    # Connection pool stats
    if hasattr(trino_client, "_pool") and trino_client._pool:
        stats_data["connection_pool"] = trino_client._pool.stats()

    # Query cache stats
    if query_cache:
        stats_data["query_cache"] = query_cache.stats()

    # Configuration
    stats_data["config"] = {
        "rate_limit_enabled": settings.rate_limit_enabled,
        "rate_limit_per_minute": settings.rate_limit_per_minute,
        "query_cache_enabled": settings.query_cache_enabled,
        "query_cache_backend": settings.query_cache_backend,
        "connection_pool_size": settings.connection_pool_size,
    }

    return stats_data


@router.post(
    "/trino/restart",
    summary="Restart Trino service",
    description="Restart the Trino container to reload connector configurations. "
    "This is required after enabling/disabling connectors.",
    responses={
        200: {
            "description": "Trino restart initiated",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "message": "Trino restart initiated",
                        "trino_status": "restarting",
                    }
                }
            },
        },
        500: {
            "description": "Failed to restart Trino",
        },
    },
)
def _create_process_result(process: Any, stdout: bytes | None, stderr: bytes | None) -> Any:
    """Create a result object from subprocess output."""
    return type(
        "Result",
        (),
        {
            "returncode": process.returncode,
            "stdout": stdout.decode("utf-8") if stdout else "",
            "stderr": stderr.decode("utf-8") if stderr else "",
        },
    )()


async def _check_docker_cli(docker_cmd: str) -> None:
    """Check if Docker CLI is available."""
    check_process = await asyncio.create_subprocess_exec(
        docker_cmd,
        "--version",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, _ = await asyncio.wait_for(check_process.communicate(), timeout=5.0)
    if check_process.returncode != 0:
        raise FileNotFoundError("Docker CLI not found")


async def _restart_with_docker_compose(
    docker_compose_cmd: list[str], work_dir: Path
) -> tuple[int, str, str]:
    """Restart Trino using docker compose."""
    result_process = await asyncio.create_subprocess_exec(
        *docker_compose_cmd,
        "restart",
        "trino",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=work_dir,
    )
    result_stdout, result_stderr = await asyncio.wait_for(
        result_process.communicate(), timeout=30.0
    )
    result = _create_process_result(result_process, result_stdout, result_stderr)
    return result.returncode, result.stdout, result.stderr


async def _restart_with_docker_restart(docker_cmd: str) -> tuple[int, str, str]:
    """Restart Trino using docker restart directly."""
    fallback_process = await asyncio.create_subprocess_exec(
        docker_cmd,
        "restart",
        "schemafusion-trino",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    fallback_stdout, fallback_stderr = await asyncio.wait_for(
        fallback_process.communicate(), timeout=30.0
    )
    result = _create_process_result(fallback_process, fallback_stdout, fallback_stderr)
    return result.returncode, result.stdout, result.stderr


async def restart_trino() -> dict[str, Any]:
    """
    Restart Trino container to reload connector configurations.

    This endpoint restarts the Trino Docker container, which is necessary
    after enabling or disabling connectors, as Trino only loads catalog
    configurations on startup.

    ⚠️ SECURITY WARNING: This endpoint requires Docker socket access, which is
    a security risk. It should be disabled in production environments.

    Returns:
        Status of the restart operation

    Raises:
        HTTPException: 503 if Docker socket access is disabled
        HTTPException: 500 if restart fails
    """
    # Check if Docker socket access is enabled
    if not settings.docker_socket_enabled:
        logger.warning("Trino restart requested but Docker socket access is disabled")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Docker socket access is disabled for security reasons. "
            "To enable (development only), set DOCKER_SOCKET_ENABLED=true. "
            "For production, restart Trino manually: docker compose restart trino",
        )

    try:
        # Try to restart Trino using docker compose
        # Check if we're running in Docker and have access to docker compose
        # Use full path to docker in case it's not in PATH
        docker_cmd = "/usr/bin/docker"
        docker_compose_cmd = ["/usr/bin/docker", "compose"]
        work_dir = Path(__file__).parent.parent.parent.parent

        # Check if docker command exists
        await _check_docker_cli(docker_cmd)

        # Try docker compose restart first
        returncode, stdout, stderr = await _restart_with_docker_compose(
            docker_compose_cmd, work_dir
        )
        if returncode == 0:
            logger.info("Trino restart initiated successfully")
            return {
                "status": "success",
                "message": "Trino restart initiated",
                "trino_status": "restarting",
                "output": stdout.strip(),
            }

        # Fallback: try docker restart directly
        logger.warning(f"docker compose restart failed: {stderr}, trying docker restart")
        returncode, stdout, stderr = await _restart_with_docker_restart(docker_cmd)
        if returncode == 0:
            logger.info("Trino restart initiated via docker restart")
            return {
                "status": "success",
                "message": "Trino restart initiated",
                "trino_status": "restarting",
                "output": stdout.strip(),
            }

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to restart Trino: {stderr}",
        )

    except TimeoutError:
        logger.error("Trino restart command timed out")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Trino restart command timed out",
        )
    except FileNotFoundError:
        logger.error("Docker command not found. Is Docker installed?")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Docker command not available. Cannot restart Trino.",
        )
    except Exception as exc:
        logger.error(f"Unexpected error restarting Trino: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to restart Trino: {str(exc)}",
        ) from exc
