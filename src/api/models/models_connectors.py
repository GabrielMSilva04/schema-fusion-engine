"""Request and Response models for connector management API."""

from typing import Any

from pydantic import BaseModel, Field


class ConnectorInfo(BaseModel):
    """Information about a connector."""

    name: str = Field(..., description="Connector name (e.g., 'mysql', 'redis')")
    enabled: bool = Field(..., description="Whether the connector is currently enabled")
    has_template: bool = Field(..., description="Whether a template file exists")
    description: str | None = Field(None, description="Connector description")
    required: bool = Field(False, description="Whether this connector is required")


class ConnectorListResponse(BaseModel):
    """Response model for listing connectors."""

    connectors: list[ConnectorInfo]
    total: int


class ConnectorConfigResponse(BaseModel):
    """Response model for connector configuration."""

    name: str
    enabled: bool
    properties: dict[str, Any] = Field(..., description="Connector properties as key-value pairs")


class EnableConnectorRequest(BaseModel):
    """Request model for enabling a connector."""

    properties: dict[str, Any] = Field(
        ...,
        description="Connector properties. If not provided, defaults from template will be used.",
    )


class UpdateConnectorRequest(BaseModel):
    """Request model for updating connector properties."""

    properties: dict[str, Any] = Field(..., description="Connector properties to update")


class ConnectorResponse(BaseModel):
    """Response model for connector operations."""

    status: str
    message: str
    connector_name: str
    enabled: bool
    restart_required: bool = Field(
        True, description="Whether Trino needs to be restarted for changes to take effect"
    )
