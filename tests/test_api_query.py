"""Integration tests for query API endpoint."""

from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient


class TestQueryEndpoint:
    """Test cases for POST /fusion/query endpoint."""

    def test_execute_query_success(self, client: TestClient, sample_query_result):
        """Test successful query execution."""
        columns, rows = sample_query_result

        with patch("src.api.query.trino_client") as mock_client:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_cursor.description = [(col,) for col in columns]
            mock_cursor.fetchmany.return_value = rows
            mock_conn.cursor.return_value = mock_cursor
            mock_conn.__enter__ = Mock(return_value=mock_conn)
            mock_conn.__exit__ = Mock(return_value=False)
            mock_client.get_connection.return_value = mock_conn

            response = client.post(
                "/fusion/query",
                json={
                    "query": "SELECT * FROM postgres.public.users LIMIT 10",
                    "catalog": "postgres",
                    "schema": "public",
                    "max_rows": 100,
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["query"] == "SELECT * FROM postgres.public.users LIMIT 10"
            assert data["columns"] == columns
            assert data["row_count"] == len(rows)
            assert data["execution_time_ms"] is not None
            assert data["error"] is None

    def test_execute_query_with_max_rows(self, client: TestClient):
        """Test query execution respects max_rows limit."""
        columns = ["id", "name"]
        rows = [(1, "Alice"), (2, "Bob"), (3, "Charlie")]

        with patch("src.api.query.trino_client") as mock_client:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_cursor.description = [(col,) for col in columns]
            mock_cursor.fetchmany.return_value = rows[:2]  # Return only 2 rows
            mock_conn.cursor.return_value = mock_cursor
            mock_conn.__enter__ = Mock(return_value=mock_conn)
            mock_conn.__exit__ = Mock(return_value=False)
            mock_client.get_connection.return_value = mock_conn

            response = client.post(
                "/fusion/query",
                json={
                    "query": "SELECT * FROM test",
                    "max_rows": 2,
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["row_count"] == 2
            mock_cursor.fetchmany.assert_called_once_with(2)

    def test_execute_query_error_handling(self, client: TestClient):
        """Test error handling in query execution."""
        with patch("src.api.query.trino_client") as mock_client:
            mock_conn = Mock()
            mock_conn.__enter__ = Mock(side_effect=Exception("Connection failed"))
            mock_conn.__exit__ = Mock(return_value=False)
            mock_client.get_connection.return_value = mock_conn

            response = client.post(
                "/fusion/query",
                json={
                    "query": "SELECT * FROM nonexistent",
                    "max_rows": 100,
                },
            )

            assert response.status_code == 200  # Returns 200 with error in body
            data = response.json()
            assert data["error"] is not None
            assert "Connection failed" in data["error"]
            assert data["columns"] is None
            assert data["rows"] is None
            assert data["execution_time_ms"] is not None

    def test_execute_query_without_catalog_schema(self, client: TestClient):
        """Test query execution without catalog and schema."""
        columns = ["id"]
        rows = [(1,)]

        with patch("src.api.query.trino_client") as mock_client:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_cursor.description = [(col,) for col in columns]
            mock_cursor.fetchmany.return_value = rows
            mock_conn.cursor.return_value = mock_cursor
            mock_conn.__enter__ = Mock(return_value=mock_conn)
            mock_conn.__exit__ = Mock(return_value=False)
            mock_client.get_connection.return_value = mock_conn

            response = client.post(
                "/fusion/query",
                json={
                    "query": "SELECT 1",
                    "catalog": None,
                    "schema": None,
                    "max_rows": 100,
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["error"] is None

    def test_execute_query_empty_result(self, client: TestClient):
        """Test query execution with empty result set."""
        with patch("src.api.query.trino_client") as mock_client:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_cursor.description = [("id",)]
            mock_cursor.fetchmany.return_value = []
            mock_conn.cursor.return_value = mock_cursor
            mock_conn.__enter__ = Mock(return_value=mock_conn)
            mock_conn.__exit__ = Mock(return_value=False)
            mock_client.get_connection.return_value = mock_conn

            response = client.post(
                "/fusion/query",
                json={
                    "query": "SELECT * FROM empty_table",
                    "max_rows": 100,
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["row_count"] == 0
            assert data["rows"] == []

