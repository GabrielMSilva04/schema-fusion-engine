from typing import Any

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from src.core.logging_config import setup_logging
from src.core.trino_client import trino_client

# Setup logging
setup_logging()


# Request/Response models
class QueryRequest(BaseModel):
    """Request model for SQL query execution."""

    query: str = Field(..., description="SQL query to execute")
    catalog: str | None = Field(None, description="Optional catalog name")
    schema: str | None = Field(None, description="Optional schema name")
    max_rows: int = Field(1000, ge=1, le=10000, description="Maximum rows to return")


class QueryResponse(BaseModel):
    """Response model for query execution."""

    query: str
    columns: list[str] | None = None
    rows: list[list[Any]] | None = None
    row_count: int = 0
    execution_time_ms: float | None = None
    error: str | None = None


def create_app() -> FastAPI:
    """
    Factory for the SchemaFusion headless API.

    This orchestrates query planning, source selection, and
    execution against Trino and underlying data sources.
    """
    app = FastAPI(
        title="SchemaFusion Headless API",
        version="0.1.0",
        description="Middleware layer for EasyBDI 2.0-style data virtualization and federation.",
    )

    @app.get("/health", tags=["system"])
    async def health() -> dict:
        """Health check endpoint."""
        return {"status": "ok", "service": "schemafusion-api"}

    @app.get("/fusion/catalogs", tags=["fusion"])
    async def list_catalogs() -> dict:
        """
        List all available catalogs (data sources) in Trino.

        Returns:
            Dictionary with list of catalog names
        """
        try:
            catalogs = trino_client.get_catalogs()
            return {"catalogs": catalogs, "count": len(catalogs)}
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Failed to fetch catalogs: {str(exc)}",
            ) from exc

    @app.get("/fusion/catalogs/{catalog}/schemas", tags=["fusion"])
    async def list_schemas(catalog: str) -> dict:
        """
        List all schemas for a specific catalog.

        Args:
            catalog: Catalog name

        Returns:
            Dictionary with list of schema names
        """
        try:
            schemas = trino_client.get_schemas(catalog)
            return {
                "catalog": catalog,
                "schemas": schemas,
                "count": len(schemas),
            }
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Failed to fetch schemas for catalog '{catalog}': {str(exc)}",
            ) from exc

    @app.get("/fusion/catalogs/{catalog}/schemas/{schema}/tables", tags=["fusion"])
    async def list_tables(catalog: str, schema: str) -> dict:
        """
        List all tables in a specific catalog and schema.

        Args:
            catalog: Catalog name
            schema: Schema name

        Returns:
            Dictionary with list of table information
        """
        try:
            tables = trino_client.get_tables(catalog, schema)
            return {
                "catalog": catalog,
                "schema": schema,
                "tables": tables,
                "count": len(tables),
            }
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    f"Failed to fetch tables for '{catalog}.{schema}': {str(exc)}"
                ),
            ) from exc

    @app.get(
        "/fusion/catalogs/{catalog}/schemas/{schema}/tables/{table}",
        tags=["fusion"],
    )
    async def get_table_info(catalog: str, schema: str, table: str) -> dict:
        """
        Get detailed information about a specific table.

        Args:
            catalog: Catalog name
            schema: Schema name
            table: Table name

        Returns:
            Dictionary with table information including columns
        """
        try:
            table_info = trino_client.get_table_info(catalog, schema, table)
            return table_info
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    f"Failed to fetch table info for '{catalog}.{schema}.{table}':"
                    f" {str(exc)}"
                ),
            ) from exc

    @app.post("/fusion/query", tags=["fusion"], response_model=QueryResponse)
    async def execute_query(request: QueryRequest) -> QueryResponse:
        """
        Execute a SQL query through Trino.

        This endpoint allows executing SQL queries that can span multiple
        catalogs and data sources, enabling data federation and virtualization.

        Args:
            request: Query request containing SQL query and optional parameters

        Returns:
            QueryResponse with results or error information

        Example:
            ```json
            {
                "query": "SELECT * FROM postgres.public.users LIMIT 10",
                "catalog": null,
                "schema": null,
                "max_rows": 1000
            }
            ```
        """
        # TODO: Implement query execution
        # - Validate query syntax
        # - Execute query via Trino client
        # - Format results (columns, rows)
        # - Handle errors gracefully
        # - Measure execution time
        # - Apply max_rows limit

        return QueryResponse(
            query=request.query,
            columns=None,
            rows=None,
            row_count=0,
            execution_time_ms=None,
            error="Query execution not yet implemented",
        )

    return app


app = create_app()


