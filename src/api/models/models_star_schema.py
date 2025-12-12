"""API models for star schema support.

Reorganized into models package for better structure.
"""

from typing import Any

from pydantic import BaseModel, Field


class MeasureDefinition(BaseModel):
    """Definition of a measure (metric) in a fact table."""

    name: str = Field(..., description="Measure name (e.g., 'total_sales')")
    aggregation: str = Field(
        default="SUM",
        description="Aggregation function: SUM, COUNT, AVG, MIN, MAX",
    )
    source_column: str = Field(..., description="Source column name in fusion view")
    description: str | None = Field(default=None, description="Measure description")


class DimensionAttribute(BaseModel):
    """Attribute definition for a dimension table."""

    name: str = Field(..., description="Attribute name (e.g., 'customer_name')")
    source_column: str = Field(..., description="Source column name in fusion view")
    data_type: str = Field(default="VARCHAR", description="Data type")
    description: str | None = Field(default=None, description="Attribute description")


class DimensionDefinition(BaseModel):
    """Definition of a dimension table."""

    name: str = Field(..., description="Dimension name (e.g., 'customer_dim')")
    source_view: str = Field(
        ..., description="Source fusion view name (must exist in Trino)"
    )
    attributes: list[DimensionAttribute] = Field(
        ..., description="List of dimension attributes"
    )
    key_column: str = Field(
        ..., description="Primary key column name (e.g., 'customer_id')"
    )
    description: str | None = Field(default=None, description="Dimension description")


class FactTableDefinition(BaseModel):
    """Definition of a fact table in a star schema."""

    name: str = Field(..., description="Fact table name (e.g., 'sales_facts')")
    source_view: str = Field(
        ..., description="Source fusion view name (must exist in Trino)"
    )
    measures: list[MeasureDefinition] = Field(..., description="List of measures")
    dimension_keys: list[str] = Field(
        ..., description="List of foreign key columns to dimensions"
    )
    grain: str | None = Field(
        default=None,
        description="Grain description (e.g., 'One row per sale transaction')",
    )
    description: str | None = Field(default=None, description="Fact table description")


class StarSchemaDefinition(BaseModel):
    """Complete star schema definition."""

    name: str = Field(..., description="Star schema name (e.g., 'sales_star_schema')")
    fact_table: FactTableDefinition = Field(..., description="Fact table definition")
    dimensions: list[DimensionDefinition] = Field(
        ..., description="List of dimension tables"
    )
    description: str | None = Field(default=None, description="Star schema description")


class CreateStarSchemaRequest(BaseModel):
    """Request to create a star schema."""

    star_schema: StarSchemaDefinition = Field(..., description="Star schema definition")


class StarSchemaQueryRequest(BaseModel):
    """Request to query a star schema."""

    star_schema_name: str = Field(..., description="Name of the star schema to query")
    measures: list[str] = Field(..., description="List of measures to aggregate")
    dimensions: list[str] = Field(
        default=[], description="List of dimension attributes to group by"
    )
    filters: dict[str, Any] = Field(
        default={}, description="Filters on dimension attributes"
    )
    limit: int | None = Field(default=None, description="Maximum number of rows")


class StarSchemaResponse(BaseModel):
    """Response for star schema operations."""

    status: str = Field(..., description="Status: 'success' or 'error'")
    message: str = Field(..., description="Status message")
    star_schema_name: str | None = Field(default=None, description="Star schema name")
    sql: str | None = Field(default=None, description="Generated SQL query")


class StarSchemaListResponse(BaseModel):
    """Response listing all star schemas."""

    star_schemas: list[dict[str, Any]] = Field(
        ..., description="List of star schema metadata"
    )

