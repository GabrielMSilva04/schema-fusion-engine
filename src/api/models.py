"""Request and Response models for SchemaFusion API."""

from typing import Any

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Request model for SQL query execution."""

    query: str = Field(..., description="SQL query to execute")
    catalog: str | None = Field(None, description="Optional catalog name")
    schema: str | None = Field(None, description="Optional schema name")  # type: ignore[assignment]
    max_rows: int = Field(1000, ge=1, le=10000, description="Maximum rows to return")


class QueryResponse(BaseModel):
    """Response model for query execution."""

    query: str
    columns: list[str] | None = None
    rows: list[list[Any]] | None = None
    row_count: int = 0
    execution_time_ms: float | None = None
    error: str | None = None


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
