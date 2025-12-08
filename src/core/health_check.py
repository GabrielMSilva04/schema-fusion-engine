"""Health check utilities for SchemaFusion services."""

import logging
import time
from typing import Any

try:
    import psycopg2
except ImportError:
    psycopg2 = None  # type: ignore[assignment, misc]

try:
    import redis
except ImportError:
    redis = None  # type: ignore[assignment, misc]

try:
    from pymongo import MongoClient
except ImportError:
    MongoClient = None  # type: ignore[assignment, misc]

from src.core.config import settings
from src.core.trino_client import trino_client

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
    if psycopg2 is None:
        return False, "PostgreSQL check unavailable: psycopg2 not installed"
    try:
        conn = psycopg2.connect(
            host=settings.trino_host,  # Using same host as Trino (localhost in dev)
            port=5432,
            user="postgres",
            password="postgres",
            database="postgres",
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
    if MongoClient is None:
        return False, "MongoDB check unavailable: pymongo not installed"
    try:
        client: MongoClient = MongoClient(
            host=settings.trino_host,  # Using same host as Trino (localhost in dev)
            port=27017,
            username="trino",
            password="trino",
            authSource="admin",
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
    if redis is None:
        return False, "Redis check unavailable: redis not installed"
    try:
        r = redis.Redis(
            host=settings.trino_host,  # Using same host as Trino (localhost in dev)
            port=6379,
            socket_connect_timeout=3,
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
