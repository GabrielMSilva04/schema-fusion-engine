"""Connector management endpoints for SchemaFusion API."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.models.models_connectors import (
    ConnectorConfigResponse,
    ConnectorInfo,
    ConnectorListResponse,
    ConnectorResponse,
    EnableConnectorRequest,
    UpdateConnectorRequest,
)
from src.api.utils import get_request_id
from src.core.infrastructure.connectors import (
    disable_connector,
    enable_connector,
    get_connector_config,
    list_connectors,
    update_connector,
)
from src.core.infrastructure.connectors import (
    validate_connectors as validate_connector_states,
)
from src.core.middleware.auth import APIKeyDep
from src.core.monitoring.events import activity_events
from src.exceptions.trino import TrinoConnectionError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/connectors", tags=["connectors"])


@router.get("/", response_model=ConnectorListResponse)
@router.get("", response_model=ConnectorListResponse, include_in_schema=False)
async def list_connectors_endpoint(
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ConnectorListResponse:
    """
    List all available connectors and their status.

    Returns information about all connectors including whether they are enabled,
    if templates exist, and their descriptions.

    Returns:
        List of connector information
    """
    try:
        connectors_data = list_connectors()
        connectors = [ConnectorInfo(**conn) for conn in connectors_data]
        return ConnectorListResponse(connectors=connectors, total=len(connectors))
    except Exception as exc:
        logger.error(f"Failed to list connectors: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list connectors: {str(exc)}",
        ) from exc


@router.get("/{connector_name}", response_model=ConnectorConfigResponse)
async def get_connector_config_endpoint(
    connector_name: str,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ConnectorConfigResponse:
    """
    Get configuration for a specific connector.

    Returns the current configuration properties for the connector,
    or template properties if the connector is not enabled.

    Args:
        connector_name: Name of the connector (e.g., 'mysql', 'redis')

    Returns:
        Connector configuration with properties
    """
    try:
        config = get_connector_config(connector_name)
        return ConnectorConfigResponse(**config)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error(f"Failed to get connector config: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get connector config: {str(exc)}",
        ) from exc


@router.post("/validate", response_model=ConnectorListResponse)
async def validate_connectors_endpoint(
    api_key: APIKeyDep,
) -> ConnectorListResponse:
    """Validate pending connector operations by checking live Trino catalogs."""

    try:
        connectors_data = validate_connector_states()
        connectors = [ConnectorInfo(**conn) for conn in connectors_data]
    except TrinoConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error(f"Failed to validate connectors: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate connectors: {str(exc)}",
        ) from exc

    return ConnectorListResponse(connectors=connectors, total=len(connectors))


@router.post("/{connector_name}/enable", response_model=ConnectorResponse)
async def enable_connector_endpoint(
    connector_name: str,
    request: EnableConnectorRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ConnectorResponse:
    """
    Enable a connector by creating its properties file.

    Creates the connector properties file with the provided configuration,
    or uses defaults from the template if no properties are provided.

    Args:
        connector_name: Name of the connector to enable
        request: Connector properties (optional, uses defaults if not provided)

    Returns:
        Response indicating success and whether restart is required
    """
    try:
        result = enable_connector(connector_name, request.properties)
        logger.info(f"Enabled connector '{connector_name}' (request_id: {request_id})")
        activity_events.add_event(
            category="connector",
            type="connector_enabled",
            message=f"Connector '{connector_name}' enabled",
            metadata={
                "connector": connector_name,
                "request_id": request_id,
            },
        )
        return ConnectorResponse(**result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error(f"Failed to enable connector '{connector_name}': {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to enable connector: {str(exc)}",
        ) from exc


@router.post("/{connector_name}/disable", response_model=ConnectorResponse)
async def disable_connector_endpoint(
    connector_name: str,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ConnectorResponse:
    """
    Disable a connector by removing its properties file.

    Args:
        connector_name: Name of the connector to disable

    Returns:
        Response indicating success and whether restart is required
    """
    try:
        result = disable_connector(connector_name)
        logger.info(f"Disabled connector '{connector_name}' (request_id: {request_id})")
        activity_events.add_event(
            category="connector",
            type="connector_disabled",
            message=f"Connector '{connector_name}' disabled",
            metadata={
                "connector": connector_name,
                "request_id": request_id,
            },
        )
        return ConnectorResponse(**result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error(f"Failed to disable connector '{connector_name}': {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to disable connector: {str(exc)}",
        ) from exc


@router.put("/{connector_name}", response_model=ConnectorResponse)
async def update_connector_endpoint(
    connector_name: str,
    request: UpdateConnectorRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> ConnectorResponse:
    """
    Update connector properties.

    Updates the properties file for an enabled connector with new values.
    The connector must be enabled first.

    Args:
        connector_name: Name of the connector to update
        request: New properties to set

    Returns:
        Response indicating success and whether restart is required
    """
    try:
        result = update_connector(connector_name, request.properties)
        logger.info(f"Updated connector '{connector_name}' (request_id: {request_id})")
        activity_events.add_event(
            category="connector",
            type="connector_updated",
            message=f"Connector '{connector_name}' updated",
            metadata={
                "connector": connector_name,
                "request_id": request_id,
            },
        )
        return ConnectorResponse(**result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error(f"Failed to update connector '{connector_name}': {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update connector: {str(exc)}",
        ) from exc
