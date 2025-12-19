"""Request and Response models for connector management API."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ConnectorInfo(BaseModel):
    """Information about a connector."""

    name: str = Field(..., description="Connector name (e.g., 'mysql', 'redis')")
    enabled: bool = Field(..., description="Whether the connector is currently enabled")
    has_template: bool = Field(..., description="Whether a template file exists")
    description: str | None = Field(None, description="Connector description")
    required: bool = Field(False, description="Whether this connector is required")
    status: Literal["pending", "enabled", "disabled", "error"] = Field(
        "disabled",
        description="Lifecycle status including pending and error states",
    )
    pending_action: Literal["enable", "disable", "update", None] = Field(
        None,
        description="Last requested action waiting for validation",
    )
    status_message: str | None = Field(
        None,
        description="Additional context for the current status",
    )
    last_validated_at: str | None = Field(
        None,
        description="ISO-8601 timestamp of the last successful validation",
    )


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


class TestServiceRequest(BaseModel):
    """Request model for testing service connectivity."""

    properties: dict[str, Any] = Field(
        ...,
        description="Connector properties to use for testing (connection URL, credentials, etc.)",
    )


class ConnectorResponse(BaseModel):
    """Response model for connector operations."""

    status: str
    message: str
    connector_name: str
    enabled: bool
    restart_required: bool = Field(
        True, description="Whether Trino needs to be restarted for changes to take effect"
    )
