"""Settings API endpoints for user preferences and system configuration."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.core.settings.settings_manager import (
    get_settings,
    reset_settings,
    update_settings,
)

router = APIRouter(prefix="/settings", tags=["settings"])


class UserPreferences(BaseModel):
    """User preference settings."""

    default_threshold: float = Field(
        default=0.8, ge=0.0, le=1.0, description="Default confidence threshold"
    )
    default_sample_size: int = Field(
        default=1000, ge=100, le=10000, description="Default sample size for instance matching"
    )
    auto_detect_join_keys: bool = Field(
        default=True, description="Auto-detect join keys by default"
    )
    type_aware_matching: bool = Field(
        default=True, description="Enable type-aware matching by default"
    )
    instance_based_matching: bool = Field(
        default=False, description="Enable instance-based matching by default"
    )


class SystemSettings(BaseModel):
    """System configuration settings."""

    cache_enabled: bool = Field(default=True, description="Enable caching")
    cache_ttl: int = Field(default=3600, ge=60, le=86400, description="Cache TTL in seconds")


class UISettings(BaseModel):
    """UI preference settings."""

    theme: str = Field(default="dark", pattern="^(light|dark|auto)$", description="UI theme")
    compact_mode: bool = Field(default=False, description="Enable compact UI mode")


class Settings(BaseModel):
    """Complete settings model."""

    preferences: UserPreferences = Field(default_factory=UserPreferences)
    system: SystemSettings = Field(default_factory=SystemSettings)
    ui: UISettings = Field(default_factory=UISettings)


@router.get("")
async def get_user_settings() -> Settings:
    """
    Get current user settings.

    Returns all user preferences, system configuration, and UI settings.
    """
    try:
        settings_dict = get_settings()
        return Settings(**settings_dict)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load settings: {exc}") from exc


@router.put("")
async def update_user_settings(settings: Settings) -> dict[str, Any]:
    """
    Update user settings.

    Validates and persists the provided settings.
    """
    try:
        update_settings(settings.model_dump())
        return {"status": "success", "message": "Settings updated successfully"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {exc}") from exc


@router.post("/reset")
async def reset_user_settings() -> Settings:
    """
    Reset settings to defaults.

    Clears all user customizations and returns default settings.
    """
    try:
        reset_settings()
        settings_dict = get_settings()
        return Settings(**settings_dict)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to reset settings: {exc}") from exc


@router.get("/schema")
async def get_settings_schema() -> dict[str, Any]:
    """
    Get settings schema for validation.

    Returns the JSON schema for the Settings model.
    """
    schema: dict[str, Any] = Settings.model_json_schema()
    return schema
