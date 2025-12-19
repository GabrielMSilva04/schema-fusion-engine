"""Health check utilities for SchemaFusion services."""

import logging
import time
from typing import Any

import redis

from src.core.infrastructure.config import settings
from src.core.query.trino_client import trino_client

logger = logging.getLogger(__name__)


def check_trino() -> tuple[bool, str]:
    """
    Check Trino connectivity and catalog availability.

    Returns:
        Tuple of (is_healthy, message)
    """
    try:
        catalogs = trino_client.get_catalogs()
        expected_catalogs = {"postgres", "mongo", "system"}
        found_catalogs = set(catalogs)
        missing = expected_catalogs - found_catalogs

        if missing:
            return (
                False,
                f"Trino connected but missing catalogs: {', '.join(sorted(missing))}",
            )

        return True, f"Trino connected with {len(catalogs)} catalogs: {', '.join(sorted(catalogs))}"
    except Exception as exc:
        return False, f"Trino connection failed: {str(exc)}"


def check_postgres() -> tuple[bool, str]:
    """
    Check PostgreSQL connectivity.

    Returns:
        Tuple of (is_healthy, message)
    """
    try:
        try:
            import psycopg2
        except ImportError:
            return False, "PostgreSQL driver (psycopg2) not installed"

        conn = psycopg2.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            user=settings.postgres_user,
            password=settings.postgres_password,
            database=settings.postgres_database,
            connect_timeout=3,
        )
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        return True, f"PostgreSQL connected: {version.split(',')[0]}"
    except Exception as exc:
        return False, f"PostgreSQL connection failed: {str(exc)}"


def check_mongodb() -> tuple[bool, str]:
    """
    Check MongoDB connectivity.

    Returns:
        Tuple of (is_healthy, message)
    """
    try:
        try:
            from pymongo import MongoClient
        except ImportError:
            return False, "MongoDB driver (pymongo) not installed"

        client: MongoClient = MongoClient(
            host=settings.mongo_host,
            port=settings.mongo_port,
            username=settings.mongo_user,
            password=settings.mongo_password,
            authSource=settings.mongo_auth_source,
            serverSelectionTimeoutMS=3000,
        )
        # Force connection by accessing server info
        server_info = client.server_info()
        version = server_info.get("version", "unknown")
        client.close()
        return True, f"MongoDB connected: version {version}"
    except Exception as exc:
        return False, f"MongoDB connection failed: {str(exc)}"


def check_redis() -> tuple[bool, str]:
    """
    Check Redis connectivity.

    Returns:
        Tuple of (is_healthy, message)
    """
    try:
        r = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            password=settings.redis_password if settings.redis_password else None,
            socket_connect_timeout=settings.redis_socket_connect_timeout,
            decode_responses=True,
        )
        # Test connection with ping
        r.ping()
        info: dict[str, Any] = r.info("server")  # type: ignore[assignment]
        version = info.get("redis_version", "unknown")
        return True, f"Redis connected: version {version}"
    except Exception as exc:
        return False, f"Redis connection failed: {str(exc)}"


def check_all() -> dict[str, Any]:
    """
    Check all service connections.

    Returns:
        Dictionary with health status of all services
    """
    results = {}
    start_time = time.time()

    # Check Trino
    trino_healthy, trino_msg = check_trino()
    results["trino"] = {"healthy": trino_healthy, "message": trino_msg}

    # Check Postgres
    postgres_healthy, postgres_msg = check_postgres()
    results["postgres"] = {"healthy": postgres_healthy, "message": postgres_msg}

    # Check MongoDB
    mongo_healthy, mongo_msg = check_mongodb()
    results["mongodb"] = {"healthy": mongo_healthy, "message": mongo_msg}

    # Check Redis
    redis_healthy, redis_msg = check_redis()
    results["redis"] = {"healthy": redis_healthy, "message": redis_msg}

    # Overall status
    all_healthy = all(
        [
            trino_healthy,
            postgres_healthy,
            mongo_healthy,
            redis_healthy,
        ],
    )
    results["overall"] = {
        "healthy": all_healthy,
        "check_duration_ms": round((time.time() - start_time) * 1000, 2),
    }

    return results
