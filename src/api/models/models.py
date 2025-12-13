"""Request and Response models for SchemaFusion API."""

from typing import Any

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """
    Request model for SQL query execution.

    Example:
        ```json
        {
            "query": "SELECT * FROM postgres.public.users LIMIT 10",
            "catalog": "postgres",
            "schema": "public",
            "max_rows": 100
        }
        ```
    """

    query: str = Field(
        ...,
        description="SQL query to execute (SELECT statements only by default)",
        examples=["SELECT * FROM postgres.public.users LIMIT 10"],
    )
    catalog: str | None = Field(
        None,
        description="Optional catalog name for the query context",
        examples=["postgres", "mongo"],
    )
    schema_name: str | None = Field(
        None,
        alias="schema",
        description="Optional schema name for the query context",
        examples=["public", "testdb"],
    )
    max_rows: int = Field(
        1000,
        ge=1,
        le=10000,
        description="Maximum number of rows to return",
        examples=[100, 1000, 5000],
    )


class QueryResponse(BaseModel):
    """
    Response model for query execution.

    Example (success):
        ```json
        {
            "query": "SELECT * FROM postgres.public.users LIMIT 10",
            "columns": ["id", "name", "email"],
            "rows": [[1, "Alice", "alice@example.com"], [2, "Bob", "bob@example.com"]],
            "row_count": 2,
            "execution_time_ms": 45.2,
            "error": null
        }
        ```

    Example (error):
        ```json
        {
            "query": "SELECT * FROM nonexistent.table",
            "columns": null,
            "rows": null,
            "row_count": 0,
            "execution_time_ms": 12.5,
            "error": "Table 'nonexistent.table' does not exist"
        }
        ```
    """

    query: str = Field(..., description="The executed SQL query")
    columns: list[str] | None = Field(
        None,
        description="List of column names (null on error)",
        examples=[["id", "name", "email"]],
    )
    rows: list[list[Any]] | None = Field(
        None,
        description="Query results as array of arrays (null on error)",
        examples=[[[1, "Alice", "alice@example.com"], [2, "Bob", "bob@example.com"]]],
    )
    row_count: int = Field(0, description="Number of rows returned")
    execution_time_ms: float | None = Field(
        None,
        description="Query execution time in milliseconds",
        examples=[45.2, 123.5],
    )
    error: str | None = Field(
        None,
        description="Error message if query failed (null on success)",
        examples=[None, "Table 'nonexistent.table' does not exist"],
    )


class MatchRequest(BaseModel):
    """Request model for schema matching."""

    source_catalog: str = Field(..., description="Source catalog name")
    source_schema: str = Field(..., description="Source schema name")
    source_table: str = Field(..., description="Source table name")
    target_catalog: str = Field(..., description="Target catalog name")
    target_schema: str = Field(..., description="Target schema name")
    target_table: str = Field(..., description="Target table name")
    threshold: float = Field(0.8, ge=0.0, le=1.0, description="Confidence threshold")
    type_aware: bool = Field(True, description="Enable type-aware matching")
    auto_detect_join_keys: bool = Field(True, description="Automatically detect join keys")
    instance_based: bool = Field(
        False, description="Enable instance-based matching (analyzes data content)"
    )
    instance_sample_size: int = Field(
        1000, ge=100, le=10000, description="Sample size for instance-based matching"
    )


class MatchResponse(BaseModel):
    """Response model for schema matching."""

    source: dict[str, Any]
    target: dict[str, Any]
    matches: list[dict[str, Any]]
    match_count: int
    threshold: float
    detected_join_keys: dict[str, str] | None = None


class BatchMatchRequest(BaseModel):
    """Request model for batch schema matching."""

    source_tables: list[dict[str, str]] = Field(
        ...,
        description="List of source table definitions: [{'catalog': '...', 'schema': '...', 'table': '...'}]",
    )
    target_tables: list[dict[str, str]] = Field(
        ...,
        description="List of target table definitions: [{'catalog': '...', 'schema': '...', 'table': '...'}]",
    )
    threshold: float = Field(0.8, ge=0.0, le=1.0, description="Confidence threshold")
    type_aware: bool = Field(True, description="Enable type-aware matching")
    auto_detect_join_keys: bool = Field(True, description="Automatically detect join keys")
    instance_based: bool = Field(
        False, description="Enable instance-based matching (analyzes data content)"
    )
    instance_sample_size: int = Field(
        1000, ge=100, le=10000, description="Sample size for instance-based matching"
    )


class BatchMatchResponse(BaseModel):
    """Response model for batch schema matching."""

    results: list[dict[str, Any]]
    total_matches: int
    successful_matches: int
    failed_matches: int


class CreateViewRequest(BaseModel):
    """Request model for creating fusion views."""

    view_name: str = Field(..., description="Name for the view")
    source_a: dict[str, str] = Field(
        ...,
        description="Source A definition: {catalog, schema, table}",
    )
    source_b: dict[str, str] = Field(
        ...,
        description="Source B definition: {catalog, schema, table}",
    )
    matches: list[dict[str, Any]] = Field(
        ...,
        description="List of column matches from matching engine",
    )
    join_key_a: str = Field("id", description="Join key column in source A")
    join_key_b: str = Field("_id", description="Join key column in source B")


class ViewResponse(BaseModel):
    """Response model for view operations."""

    status: str
    message: str
    view_name: str | None = None
    sql: str | None = None


class FusionViewListResponse(BaseModel):
    """Response model for listing fusion views."""

    views: list[dict[str, Any]]
    total: int


class FusionViewResponse(BaseModel):
    """Response model for a single fusion view."""

    view_name: str
    description: str | None
    fusion_type: str
    source_count: int
    sources: list[dict[str, Any]]
    matches: list[dict[str, Any]]
    join_keys: list[dict[str, str]] | None
    view_sql: str
    view_catalog: str
    view_schema: str
    enable_type_coercion: bool
    created_at: str | None
    updated_at: str | None
