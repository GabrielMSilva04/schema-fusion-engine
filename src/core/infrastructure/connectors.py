"""Connector management core functionality.

This module provides connector management functionality that can be used
by both the API and CLI layers. It handles reading/writing connector
properties files and managing connector state.
"""

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def get_catalog_dir() -> Path:
    """Get the Trino catalog directory path."""
    # Try Docker path first (when running in container)
    docker_path = Path("/etc/trino/catalog")
    if docker_path.exists():
        return docker_path
    # Fallback to local development path
    return Path(__file__).parent.parent.parent.parent / "docker" / "trino" / "catalog"


# Connector definitions
CONNECTOR_DEFINITIONS: dict[str, dict[str, Any]] = {
    "mysql": {
        "description": "MySQL database connector",
        "required": False,
        "template_file": "mysql.properties.example",
        "properties_file": "mysql.properties",
        "default_properties": {
            "connector.name": "mysql",
            "connection-url": "jdbc:mysql://mysql:3306",
            "connection-user": "root",
            "connection-password": "mysql",
        },
    },
    "redis": {
        "description": "Redis key-value store connector",
        "required": False,
        "template_file": "redis.properties.example",
        "properties_file": "redis.properties",
        "default_properties": {
            "connector.name": "redis",
            "redis.nodes": "redis:6379",
        },
    },
    "kafka": {
        "description": "Kafka streaming data connector",
        "required": False,
        "template_file": "kafka.properties.example",
        "properties_file": "kafka.properties",
        "default_properties": {
            "connector.name": "kafka",
            "kafka.nodes": "kafka:29092",
            "kafka.table-names": "",
            "kafka.hide-internal-columns": "true",
        },
    },
    "gsheets": {
        "description": "Google Sheets connector",
        "required": False,
        "template_file": "gsheets.properties.example",
        "properties_file": "gsheets.properties",
        "default_properties": {
            "connector.name": "gsheets",
            "gsheets.credentials-path": "/etc/trino/gsheets-credentials.json",
            "gsheets.metadata-sheet-id": "${ENV:GSHEETS_METADATA_SHEET_ID}",
        },
    },
}


def read_properties_file(file_path: Path) -> dict[str, str]:
    """Read a properties file and return as dictionary."""
    properties: dict[str, str] = {}
    if not file_path.exists():
        return properties

    with open(file_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith("#"):
                continue
            # Parse key=value
            if "=" in line:
                key, value = line.split("=", 1)
                properties[key.strip()] = value.strip()
    return properties


def write_properties_file(file_path: Path, properties: dict[str, Any]) -> None:
    """Write properties dictionary to a properties file."""
    # Ensure directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "w", encoding="utf-8") as f:
        for key, value in properties.items():
            f.write(f"{key}={value}\n")


def is_connector_enabled(connector_name: str) -> bool:
    """Check if a connector is enabled (properties file exists)."""
    if connector_name not in CONNECTOR_DEFINITIONS:
        return False
    catalog_dir = get_catalog_dir()
    props_file = catalog_dir / CONNECTOR_DEFINITIONS[connector_name]["properties_file"]
    exists: bool = props_file.exists()
    return exists


def list_connectors() -> list[dict[str, Any]]:
    """List all available connectors and their status."""
    catalog_dir = get_catalog_dir()
    connectors: list[dict[str, Any]] = []

    for name, definition in CONNECTOR_DEFINITIONS.items():
        template_file = catalog_dir / definition["template_file"]
        enabled = is_connector_enabled(name)

        connectors.append(
            {
                "name": name,
                "enabled": enabled,
                "has_template": template_file.exists(),
                "description": definition["description"],
                "required": definition.get("required", False),
            }
        )

    return connectors


def get_connector_config(connector_name: str) -> dict[str, Any]:
    """Get configuration for a specific connector."""
    if connector_name not in CONNECTOR_DEFINITIONS:
        raise ValueError(f"Connector '{connector_name}' not found")

    catalog_dir = get_catalog_dir()
    definition = CONNECTOR_DEFINITIONS[connector_name]
    props_file = catalog_dir / definition["properties_file"]
    enabled = props_file.exists()

    if enabled:
        properties = read_properties_file(props_file)
    else:
        # Return default properties from template
        properties = definition["default_properties"].copy()

    return {
        "name": connector_name,
        "enabled": enabled,
        "properties": properties,
    }


def enable_connector(
    connector_name: str, properties: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Enable a connector by creating its properties file."""
    if connector_name not in CONNECTOR_DEFINITIONS:
        raise ValueError(f"Connector '{connector_name}' not found")

    catalog_dir = get_catalog_dir()
    definition = CONNECTOR_DEFINITIONS[connector_name]
    props_file = catalog_dir / definition["properties_file"]

    if props_file.exists():
        raise ValueError(f"Connector '{connector_name}' is already enabled")

    # Merge provided properties with defaults
    final_properties = definition["default_properties"].copy()
    if properties:
        final_properties.update(properties)

    # Ensure connector.name is set correctly
    final_properties["connector.name"] = connector_name

    # Write properties file
    write_properties_file(props_file, final_properties)

    logger.info(f"Enabled connector '{connector_name}'")

    return {
        "status": "success",
        "message": f"Connector '{connector_name}' enabled successfully",
        "connector_name": connector_name,
        "enabled": True,
        "restart_required": True,
    }


def disable_connector(connector_name: str) -> dict[str, Any]:
    """Disable a connector by removing its properties file."""
    if connector_name not in CONNECTOR_DEFINITIONS:
        raise ValueError(f"Connector '{connector_name}' not found")

    definition = CONNECTOR_DEFINITIONS[connector_name]

    # Check if connector is required
    if definition.get("required", False):
        raise ValueError(f"Connector '{connector_name}' is required and cannot be disabled")

    catalog_dir = get_catalog_dir()
    props_file = catalog_dir / definition["properties_file"]

    if not props_file.exists():
        raise ValueError(f"Connector '{connector_name}' is not enabled")

    props_file.unlink()
    logger.info(f"Disabled connector '{connector_name}'")

    return {
        "status": "success",
        "message": f"Connector '{connector_name}' disabled successfully",
        "connector_name": connector_name,
        "enabled": False,
        "restart_required": True,
    }


def update_connector(connector_name: str, properties: dict[str, Any]) -> dict[str, Any]:
    """Update connector properties."""
    if connector_name not in CONNECTOR_DEFINITIONS:
        raise ValueError(f"Connector '{connector_name}' not found")

    catalog_dir = get_catalog_dir()
    definition = CONNECTOR_DEFINITIONS[connector_name]
    props_file = catalog_dir / definition["properties_file"]

    if not props_file.exists():
        raise ValueError(f"Connector '{connector_name}' is not enabled. Enable it first.")

    # Read current properties
    current_properties = read_properties_file(props_file)

    # Update with new properties
    current_properties.update(properties)

    # Ensure connector.name is set correctly
    current_properties["connector.name"] = connector_name

    # Write updated properties
    write_properties_file(props_file, current_properties)

    logger.info(f"Updated connector '{connector_name}'")

    return {
        "status": "success",
        "message": f"Connector '{connector_name}' updated successfully",
        "connector_name": connector_name,
        "enabled": True,
        "restart_required": True,
    }
