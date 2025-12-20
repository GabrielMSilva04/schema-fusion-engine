"""Settings manager for persistent user preferences and system configuration."""

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Settings file location
SETTINGS_DIR = Path(__file__).parent.parent.parent.parent / "data"
SETTINGS_FILE = SETTINGS_DIR / "user_settings.json"

# Default settings
DEFAULT_SETTINGS = {
    "preferences": {
        "default_threshold": 0.8,
        "default_sample_size": 1000,
        "auto_detect_join_keys": True,
        "type_aware_matching": True,
        "instance_based_matching": False,
    },
    "system": {
        "cache_enabled": True,
        "cache_ttl": 3600,
    },
    "ui": {
        "theme": "dark",
        "compact_mode": False,
    },
}


def _ensure_settings_dir() -> None:
    """Ensure settings directory exists."""
    SETTINGS_DIR.mkdir(parents=True, exist_ok=True)


def _load_settings_from_file() -> dict[str, Any]:
    """Load settings from file."""
    if not SETTINGS_FILE.exists():
        return DEFAULT_SETTINGS.copy()

    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            loaded_settings: dict[str, Any] = json.load(f)
            return loaded_settings
    except Exception as exc:
        logger.warning(f"Failed to load settings file: {exc}. Using defaults.")
        return DEFAULT_SETTINGS.copy()


def _save_settings_to_file(settings: dict[str, Any]) -> None:
    """Save settings to file."""
    _ensure_settings_dir()
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except Exception as exc:
        logger.error(f"Failed to save settings: {exc}")
        raise


def get_settings() -> dict[str, Any]:
    """
    Get current settings.

    Returns settings from file or defaults if file doesn't exist.
    """
    return _load_settings_from_file()


def update_settings(new_settings: dict[str, Any]) -> None:
    """
    Update settings with new values.

    Merges new settings with existing ones and saves to file.
    """
    current = _load_settings_from_file()

    # Deep merge settings
    for category, values in new_settings.items():
        if category in current and isinstance(values, dict):
            current[category].update(values)
        else:
            current[category] = values

    _save_settings_to_file(current)
    logger.info("Settings updated successfully")


def reset_settings() -> None:
    """
    Reset settings to defaults.

    Removes custom settings file and reverts to defaults.
    """
    if SETTINGS_FILE.exists():
        SETTINGS_FILE.unlink()
        logger.info("Settings reset to defaults")
    else:
        logger.info("No custom settings to reset")


def get_preference(key: str, default: Any = None) -> Any:
    """
    Get a specific preference value.

    Args:
        key: Dot-notation key (e.g., 'preferences.default_threshold')
        default: Default value if key not found

    Returns:
        Preference value or default
    """
    settings = get_settings()
    keys = key.split(".")

    value = settings
    for k in keys:
        if isinstance(value, dict) and k in value:
            value = value[k]
        else:
            return default

    return value
