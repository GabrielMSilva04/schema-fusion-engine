"""Pytest configuration and shared fixtures."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from src.main import create_app


@pytest.fixture(autouse=True)
def disable_auth() -> Generator[None]:
    """Disable API key authentication for all tests."""
    # Patch settings to disable authentication
    with patch("src.core.infrastructure.config.settings.api_key_enabled", False):
        with patch("src.core.infrastructure.config.settings.api_key", ""):
            yield


@pytest.fixture
def app() -> Any:
    """Create FastAPI application instance for testing."""
    return create_app()


@pytest.fixture
def client(app: Any) -> TestClient:
    """Create test client for API endpoints."""
    return TestClient(app)


@pytest.fixture
def mock_trino_connection() -> Generator[Mock]:
    """Mock Trino connection for testing."""
    mock_conn = Mock()
    mock_cursor = Mock()
    mock_conn.cursor.return_value = mock_cursor
    mock_conn.__enter__ = Mock(return_value=mock_conn)
    mock_conn.__exit__ = Mock(return_value=False)
    yield mock_conn


@pytest.fixture
def mock_trino_cursor(mock_trino_connection: Mock) -> Mock:
    """Mock Trino cursor for testing."""
    cursor: Mock = mock_trino_connection.cursor.return_value
    return cursor


@pytest.fixture
def mock_trino_client() -> Generator[Any]:
    """Mock TrinoClient for testing."""
    with patch("src.core.trino_client.trino_client") as mock_client:
        yield mock_client


@pytest.fixture
def sample_table_info() -> dict[str, Any]:
    """Sample table information for testing."""
    return {
        "catalog": "postgres",
        "schema": "public",
        "table": "users",
        "columns": [
            {"name": "id", "type": "integer", "extra": None, "comment": None},
            {"name": "name", "type": "varchar", "extra": None, "comment": None},
            {"name": "email", "type": "varchar", "extra": None, "comment": None},
        ],
    }


@pytest.fixture
def sample_columns() -> list[str]:
    """Sample column names for testing."""
    return ["id", "name", "email", "created_at"]


@pytest.fixture
def sample_matches() -> list[dict[str, Any]]:
    """Sample schema matches for testing."""
    return [
        {"source_col": "name", "target_col": "name", "confidence": 1.0},
        {"source_col": "email", "target_col": "email", "confidence": 1.0},
        {"source_col": "id", "target_col": "_id", "confidence": 0.8},
    ]


@pytest.fixture
def sample_query_result() -> tuple[list[str], list[tuple[Any, ...]]]:
    """Sample query result (columns, rows) for testing."""
    columns = ["id", "name", "email"]
    rows = [
        (1, "Alice", "alice@example.com"),
        (2, "Bob", "bob@example.com"),
        (3, "Charlie", "charlie@example.com"),
    ]
    return columns, rows
