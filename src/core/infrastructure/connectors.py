"""Connector management core functionality.

This module provides connector management functionality that can be used
by both the API and CLI layers. It handles reading/writing connector
properties files, persisting desired state, and managing connector validation.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from src.exceptions.trino import TrinoConnectionError

logger = logging.getLogger(__name__)


def get_catalog_dir() -> Path:
    """Get the Trino catalog directory path."""
    # Try Docker path first (when running in container)
    docker_path = Path("/etc/trino/catalog")
    if docker_path.exists():
        return docker_path
    # Fallback to local development path
    local_path = Path(__file__).parent.parent.parent.parent / "docker" / "trino" / "catalog"
    # If local path exists, use it (for local dev or if volume mount isn't working)
    if local_path.exists():
        return local_path
    # Last resort: try /app/docker/trino/catalog (container build path)
    app_path = Path("/app/docker/trino/catalog")
    if app_path.exists():
        return app_path
    # Return docker_path anyway (will be created by volume mount)
    return docker_path


STATE_FILE_NAME = "connector_state.json"
STATE_PENDING = "pending"
STATE_ENABLED = "enabled"
STATE_DISABLED = "disabled"
STATE_ERROR = "error"

ACTION_ENABLE = "enable"
ACTION_DISABLE = "disable"
ACTION_UPDATE = "update"

# Connector property key constant
CONNECTOR_NAME_KEY = "connector.name"


# Connector definitions
# NOTE: Default credentials are for development only.
# In production, these should be overridden via environment variables or secure configuration.
CONNECTOR_DEFINITIONS: dict[str, dict[str, Any]] = {
    "postgres": {
        "description": "PostgreSQL database connector",
        "required": True,
        "template_file": "postgres.properties.example",
        "properties_file": "postgres.properties",
        "default_properties": {
            CONNECTOR_NAME_KEY: "postgresql",
            "connection-url": "jdbc:postgresql://postgres:5432/postgres",
            "connection-user": "postgres",
            "connection-password": "postgres",  # nosec - dev default only
        },
    },
    "mongo": {
        "description": "MongoDB NoSQL database connector",
        "required": True,
        "template_file": "mongo.properties.example",
        "properties_file": "mongo.properties",
        "default_properties": {
            CONNECTOR_NAME_KEY: "mongodb",
            "mongodb.connection-url": "mongodb://trino:trino@mongo:27017",  # nosec - dev default only
            "mongodb.connection-min-size": "1",
            "mongodb.connection-max-size": "10",
        },
    },
    "mysql": {
        "description": "MySQL database connector",
        "required": False,
        "template_file": "mysql.properties.example",
        "properties_file": "mysql.properties",
        "default_properties": {
            CONNECTOR_NAME_KEY: "mysql",
            "connection-url": "jdbc:mysql://mysql:3306",
            "connection-user": "root",
            "connection-password": "mysql",  # nosec - dev default only
        },
    },
    "redis": {
        "description": "Redis key-value store connector",
        "required": False,
        "template_file": "redis.properties.example",
        "properties_file": "redis.properties",
        "default_properties": {
            CONNECTOR_NAME_KEY: "redis",
            "redis.nodes": "redis:6379",
        },
    },
    "kafka": {
        "description": "Kafka streaming data connector",
        "required": False,
        "template_file": "kafka.properties.example",
        "properties_file": "kafka.properties",
        "default_properties": {
            CONNECTOR_NAME_KEY: "kafka",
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
            CONNECTOR_NAME_KEY: "gsheets",
            "gsheets.credentials-path": "/etc/trino/gsheets-credentials.json",
            "gsheets.metadata-sheet-id": "${ENV:GSHEETS_METADATA_SHEET_ID}",
        },
    },
}


def _state_file_path() -> Path:
    return get_catalog_dir() / STATE_FILE_NAME


def _load_connector_state() -> dict[str, dict[str, Any]]:
    state_file = _state_file_path()
    if not state_file.exists():
        return {}
    try:
        with open(state_file, encoding="utf-8") as handle:
            data = json.load(handle)
        return cast(dict[str, dict[str, Any]], data)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning(f"Failed to read connector state file: {exc}")
        return {}


def _save_connector_state(state: dict[str, dict[str, Any]]) -> None:
    state_file = _state_file_path()
    try:
        with open(state_file, "w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2)
    except Exception as exc:  # pragma: no cover - defensive
        logger.error(f"Failed to persist connector state: {exc}")


def _normalize_state(state: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Coerce outdated error entries back to pending when restart is needed."""

    updated = False
    for entry in state.values():
        if entry.get("status") == STATE_ERROR and entry.get("pending_action"):
            entry["status"] = STATE_PENDING
            updated = True

    if updated:
        _save_connector_state(state)

    return state


def _set_pending_state(
    connector_name: str,
    requested_state: str,
    pending_action: str,
    status_message: str | None = None,
) -> None:
    state = _load_connector_state()
    now = datetime.now(UTC).isoformat()
    base_message = status_message or "Awaiting Trino restart to validate changes"
    state[connector_name] = {
        "status": STATE_PENDING,
        "requested_state": requested_state,
        "pending_action": pending_action,
        "status_message": base_message,
        "last_validated_at": state.get(connector_name, {}).get("last_validated_at"),
        "updated_at": now,
    }
    _save_connector_state(state)


def _mark_pending_waiting_for_trino(
    state: dict[str, dict[str, Any]],
    error_detail: str | None = None,
) -> None:
    """Update pending entries when Trino is unavailable or restarting."""

    now = datetime.now(UTC).isoformat()
    trimmed_detail = (error_detail or "").strip()
    if trimmed_detail and len(trimmed_detail) > 200:
        trimmed_detail = f"{trimmed_detail[:197]}..."
    message_suffix = f": {trimmed_detail}" if trimmed_detail else "."
    status_message = f"Awaiting Trino restart to validate connectors{message_suffix}"

    pending_statuses = {STATE_PENDING, STATE_ERROR}
    updated = False
    for entry in state.values():
        if entry.get("status") not in pending_statuses:
            continue
        entry.update(
            {
                "status": STATE_PENDING,
                "status_message": status_message,
                "updated_at": now,
            }
        )
        updated = True

    if updated:
        _save_connector_state(state)


def _update_state_entry(connector_name: str, **updates: Any) -> None:
    state = _load_connector_state()
    entry = state.setdefault(connector_name, {})
    entry.update(updates)
    entry["updated_at"] = datetime.now(UTC).isoformat()
    _save_connector_state(state)


def _build_status_payload(
    connector_name: str,
    enabled: bool,
    state: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    entry = state.get(connector_name)
    default_status = STATE_ENABLED if enabled else STATE_DISABLED

    # If entry exists and has a status, use it (especially for pending state)
    # Otherwise, use default based on enabled state
    if entry:
        status = entry.get("status", default_status)
        # If there's a pending_action, ensure status is pending
        if entry.get("pending_action") and status != STATE_PENDING:
            status = STATE_PENDING
    else:
        status = default_status

    return {
        "status": status,
        "pending_action": entry.get("pending_action") if entry else None,
        "status_message": entry.get("status_message") if entry else None,
        "last_validated_at": entry.get("last_validated_at") if entry else None,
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
                # Unescape common escape sequences
                value = value.replace("\\n", "\n").replace("\\\\", "\\")
                properties[key.strip()] = value.strip()
    return properties


def write_properties_file(file_path: Path, properties: dict[str, Any]) -> None:
    """Write properties dictionary to a properties file."""
    # Ensure directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "w", encoding="utf-8") as f:
        for key, value in properties.items():
            # Convert value to string and escape special characters
            value_str = str(value)
            # Escape newlines and backslashes for properties file format
            value_str = value_str.replace("\\", "\\\\").replace("\n", "\\n")
            f.write(f"{key}={value_str}\n")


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
    state = _normalize_state(_load_connector_state())
    connectors: list[dict[str, Any]] = []

    for name, definition in CONNECTOR_DEFINITIONS.items():
        template_file = catalog_dir / definition["template_file"]
        enabled = is_connector_enabled(name)
        status_payload = _build_status_payload(name, enabled, state)

        connectors.append(
            {
                "name": name,
                "enabled": enabled,
                "has_template": template_file.exists(),
                "description": definition["description"],
                "required": definition.get("required", False),
                **status_payload,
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
    final_properties[CONNECTOR_NAME_KEY] = connector_name

    # Write properties file
    write_properties_file(props_file, final_properties)

    logger.info(f"Enabled connector '{connector_name}'")
    _set_pending_state(
        connector_name,
        requested_state=STATE_ENABLED,
        pending_action=ACTION_ENABLE,
    )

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
    _set_pending_state(
        connector_name,
        requested_state=STATE_DISABLED,
        pending_action=ACTION_DISABLE,
    )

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
    current_properties[CONNECTOR_NAME_KEY] = connector_name

    # Write updated properties
    write_properties_file(props_file, current_properties)

    logger.info(f"Updated connector '{connector_name}'")
    _set_pending_state(
        connector_name,
        requested_state=STATE_ENABLED,
        pending_action=ACTION_UPDATE,
        status_message="Awaiting Trino restart to apply configuration changes",
    )

    return {
        "status": "success",
        "message": f"Connector '{connector_name}' updated successfully",
        "connector_name": connector_name,
        "enabled": True,
        "restart_required": True,
    }


def _get_catalog_set() -> tuple[set[str] | None, str | None]:
    """Get set of available Trino catalogs, or (None, error_detail) if Trino is unavailable."""
    from src.core.query.trino_client import trino_client  # Local import to avoid cycles

    try:
        return set(trino_client.get_catalogs()), None
    except TrinoConnectionError as exc:  # Gracefully handle Trino restarts
        error_detail = exc.details.get("error") if hasattr(exc, "details") else None
        logger.warning(
            "Trino unavailable during connector validation: %s",
            error_detail or exc,
        )
        return None, error_detail or str(exc)


def _update_entry_for_enabled_state(
    entry: dict[str, Any],
    actual_enabled: bool,
    now: str,
) -> None:
    """Update state entry when requested state is ENABLED."""
    if actual_enabled:
        entry.update(
            {
                "status": STATE_ENABLED,
                "pending_action": None,
                "status_message": None,
                "last_validated_at": now,
            }
        )
    else:
        entry.update(
            {
                "status": STATE_PENDING,
                "pending_action": entry.get("pending_action") or ACTION_ENABLE,
                "status_message": "Awaiting Trino restart to load this connector.",
                "last_validated_at": now,
            }
        )


def _update_entry_for_disabled_state(
    entry: dict[str, Any],
    actual_enabled: bool,
    now: str,
) -> None:
    """Update state entry when requested state is DISABLED."""
    if not actual_enabled:
        entry.update(
            {
                "status": STATE_DISABLED,
                "pending_action": None,
                "status_message": None,
                "last_validated_at": now,
            }
        )
    else:
        entry.update(
            {
                "status": STATE_PENDING,
                "pending_action": entry.get("pending_action") or ACTION_DISABLE,
                "status_message": "Connector still active in Trino. Restart the engine to unload it.",
                "last_validated_at": now,
            }
        )


def _validate_connector_entry(
    connector_name: str,
    entry: dict[str, Any],
    catalog_set: set[str],
    now: str,
) -> None:
    """Validate a single connector entry against actual Trino state."""
    requested_state = entry.get("requested_state", STATE_ENABLED)
    actual_enabled = connector_name in catalog_set

    if requested_state == STATE_ENABLED:
        _update_entry_for_enabled_state(entry, actual_enabled, now)
    elif requested_state == STATE_DISABLED:
        _update_entry_for_disabled_state(entry, actual_enabled, now)

    entry["updated_at"] = now


def validate_connectors() -> list[dict[str, Any]]:
    """Validate pending connector operations against live Trino catalogs."""

    state = _normalize_state(_load_connector_state())
    # If nothing is pending we can short-circuit
    pending_entries = [
        name for name, entry in state.items() if entry.get("status") in {STATE_PENDING, STATE_ERROR}
    ]
    if not pending_entries:
        return list_connectors()

    catalog_set, error_detail = _get_catalog_set()
    if catalog_set is None:
        # Trino unavailable - mark all as waiting
        _mark_pending_waiting_for_trino(state, error_detail)
        return list_connectors()

    now = datetime.now(UTC).isoformat()
    for connector_name, entry in state.items():
        if entry.get("status") not in {STATE_PENDING, STATE_ERROR}:
            continue

        _validate_connector_entry(connector_name, entry, catalog_set, now)

    _save_connector_state(state)
    return list_connectors()
