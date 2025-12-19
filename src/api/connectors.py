"""Connector management endpoints for SchemaFusion API."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.models.models_connectors import (
    ConnectorConfigResponse,
    ConnectorInfo,
    ConnectorListResponse,
    ConnectorResponse,
    EnableConnectorRequest,
    TestServiceRequest,
    UpdateConnectorRequest,
)
from src.api.utils import get_request_id
from src.core.infrastructure.connectors import (
    CONNECTOR_DEFINITIONS,
    disable_connector,
    enable_connector,
    get_connector_config,
    is_connector_enabled,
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


@router.post("/{connector_name}/test", response_model=dict[str, Any])
async def test_connector_connectivity_endpoint(
    connector_name: str,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict[str, Any]:
    """
    Test connectivity for a connector by attempting to query Trino.

    This endpoint tests if a connector can successfully connect to its data source
    by querying Trino for the connector's catalog and attempting to list schemas.

    Args:
        connector_name: Name of the connector to test

    Returns:
        Test result with success status and details
    """
    from src.core.query.trino_client import trino_client
    from src.exceptions.trino import TrinoConnectionError

    try:
        # Check if connector exists
        if connector_name not in CONNECTOR_DEFINITIONS:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Connector '{connector_name}' not found",
            )

        # Check if connector is enabled
        if not is_connector_enabled(connector_name):
            return {
                "success": False,
                "message": f"Connector '{connector_name}' is not enabled",
                "error": "Connector must be enabled and Trino restarted before testing connectivity",
                "connector": connector_name,
            }

        # Test connectivity by querying Trino for the catalog
        try:
            catalogs = trino_client.get_catalogs()
            if connector_name not in catalogs:
                return {
                    "success": False,
                    "message": f"Connector '{connector_name}' is not available in Trino",
                    "error": "The connector catalog is not present in Trino. Try restarting Trino.",
                    "connector": connector_name,
                    "available_catalogs": catalogs,
                }

            # Try to list schemas to verify connectivity
            try:
                schemas = trino_client.get_schemas(connector_name)
                return {
                    "success": True,
                    "message": f"Connector '{connector_name}' is connected and working",
                    "connector": connector_name,
                    "catalog": connector_name,
                    "schemas_count": len(schemas),
                    "schemas": schemas[:10],  # Return first 10 schemas
                }
            except TrinoConnectionError as schema_exc:
                return {
                    "success": False,
                    "message": f"Connector '{connector_name}' catalog exists but cannot list schemas",
                    "error": str(schema_exc),
                    "connector": connector_name,
                    "catalog": connector_name,
                }
            except Exception as schema_exc:
                return {
                    "success": False,
                    "message": f"Error querying connector '{connector_name}'",
                    "error": str(schema_exc),
                    "connector": connector_name,
                    "catalog": connector_name,
                }

        except TrinoConnectionError as exc:
            return {
                "success": False,
                "message": "Cannot connect to Trino",
                "error": str(exc),
                "connector": connector_name,
            }
        except Exception as exc:
            logger.error(f"Failed to test connector '{connector_name}': {exc}")
            return {
                "success": False,
                "message": f"Failed to test connector '{connector_name}'",
                "error": str(exc),
                "connector": connector_name,
            }

    except HTTPException:
        raise
    except Exception as exc:
        # Log error without user-controlled data (connector_name is safe, but exc may contain sensitive info)
        logger.error(
            "Unexpected error testing connector", exc_info=exc, extra={"connector": connector_name}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to test connector",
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


def _test_mysql_service(connection_url: str, user: str, password: str) -> dict[str, Any]:
    """Test MySQL service connectivity."""
    try:
        import pymysql  # type: ignore[import-untyped]

        # Parse JDBC URL: jdbc:mysql://host:port[/database]
        url = connection_url.replace("jdbc:mysql://", "")
        if "/" in url:
            host_port, database = url.split("/", 1)
        else:
            host_port = url
            database = None

        if ":" in host_port:
            host, port_str = host_port.split(":")
            port = int(port_str)
        else:
            host = host_port
            port = 3306

        # Connect and test
        conn = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            connect_timeout=5,
        )
        cur = conn.cursor()
        cur.execute("SELECT VERSION()")
        version = cur.fetchone()[0]
        cur.execute("SHOW DATABASES")
        databases = [row[0] for row in cur.fetchall()]
        cur.close()
        conn.close()

        return {
            "success": True,
            "message": "MySQL service is reachable and accessible",
            "version": version,
            "host": host,
            "port": port,
            "databases_count": len(databases),
            "databases": databases[:10],  # Return first 10 databases
        }
    except ImportError:
        return {
            "success": False,
            "message": "MySQL driver (pymysql) not installed",
            "error": "Cannot test MySQL connectivity without pymysql driver",
        }
    except Exception as exc:
        return {
            "success": False,
            "message": "Failed to connect to MySQL service",
            "error": str(exc),
        }


def _test_redis_service(redis_nodes: str) -> dict[str, Any]:
    """Test Redis service connectivity."""
    try:
        import redis

        # Parse nodes: host:port or host:port,host:port
        nodes = redis_nodes.split(",")
        first_node = nodes[0].strip()
        if ":" in first_node:
            host, port_str = first_node.split(":")
            port = int(port_str)
        else:
            host = first_node
            port = 6379

        # Connect and test
        r = redis.Redis(
            host=host,
            port=port,
            socket_connect_timeout=5,
            decode_responses=True,
        )
        r.ping()
        info: dict[str, Any] = r.info("server")  # type: ignore[assignment]
        version = info.get("redis_version", "unknown")
        r.close()

        return {
            "success": True,
            "message": "Redis service is reachable and accessible",
            "version": version,
            "host": host,
            "port": port,
            "nodes": nodes,
        }
    except ImportError:
        return {
            "success": False,
            "message": "Redis driver (redis) not installed",
            "error": "Cannot test Redis connectivity without redis driver",
        }
    except Exception as exc:
        return {
            "success": False,
            "message": "Failed to connect to Redis service",
            "error": str(exc),
        }


def _test_kafka_service(kafka_nodes: str) -> dict[str, Any]:
    """Test Kafka service connectivity."""
    try:
        from kafka import KafkaAdminClient

        # Parse nodes: host:port or host:port,host:port
        nodes = [node.strip() for node in kafka_nodes.split(",")]

        # Connect and test
        admin_client = KafkaAdminClient(
            bootstrap_servers=nodes,
            request_timeout_ms=5000,
            api_version=(0, 10, 1),
        )
        # List topics to verify connectivity
        topics = admin_client.list_topics()
        admin_client.close()

        return {
            "success": True,
            "message": "Kafka service is reachable and accessible",
            "hosts": nodes,
            "topics_count": len(topics),
            "topics": list(topics)[:10],  # Return first 10 topics
        }
    except ImportError:
        return {
            "success": False,
            "message": "Kafka driver (kafka-python) not installed",
            "error": "Cannot test Kafka connectivity without kafka-python driver",
        }
    except Exception as exc:
        return {
            "success": False,
            "message": "Failed to connect to Kafka service",
            "error": str(exc),
        }


@router.post("/{connector_name}/test-service", response_model=dict[str, Any])
async def test_service_connectivity_endpoint(
    connector_name: str,
    request: TestServiceRequest,
    api_key: APIKeyDep,
    request_id: str = Depends(get_request_id),
) -> dict[str, Any]:
    """
    Test service connectivity before enabling a connector.

    This endpoint tests if the underlying service (MySQL, Redis, Kafka, etc.)
    is reachable and accessible using the provided connection properties.
    This allows you to verify connectivity before enabling the connector.

    Args:
        connector_name: Name of the connector to test
        request: Connector properties to use for testing

    Returns:
        Test result with success status and details
    """
    try:
        # Check if connector exists
        if connector_name not in CONNECTOR_DEFINITIONS:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Connector '{connector_name}' not found",
            )

        # Merge provided properties with defaults
        definition = CONNECTOR_DEFINITIONS[connector_name]
        properties = definition["default_properties"].copy()
        properties.update(request.properties)

        # Test based on connector type
        if connector_name == "mysql":
            connection_url = properties.get("connection-url", "")
            user = properties.get("connection-user", "root")
            password = properties.get("connection-password", "")
            result = _test_mysql_service(connection_url, user, password)

        elif connector_name == "redis":
            redis_nodes = properties.get("redis.nodes", "")
            result = _test_redis_service(redis_nodes)

        elif connector_name == "kafka":
            kafka_nodes = properties.get("kafka.nodes", "")
            result = _test_kafka_service(kafka_nodes)

        else:
            return {
                "success": False,
                "message": f"Service connectivity testing not yet implemented for '{connector_name}'",
                "error": "This connector type does not support service connectivity testing",
                "connector": connector_name,
            }

        result["connector"] = connector_name
        return result

    except HTTPException:
        raise
    except Exception as exc:
        # Log error without user-controlled data (connector_name is safe, but exc may contain sensitive info)
        logger.error(
            "Unexpected error testing service connectivity",
            exc_info=exc,
            extra={"connector": connector_name},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to test service connectivity",
        ) from exc
