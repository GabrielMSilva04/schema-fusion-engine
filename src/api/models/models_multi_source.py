"""Request and Response models for multi-source fusion views (3+ sources)."""

from typing import Any

from pydantic import BaseModel, Field, model_validator

from src.core.settings.settings_manager import get_preference


class MultiSourceViewRequest(BaseModel):
    """
    Request model for creating fusion views with 3+ sources.

    Example:
        ```json
        {
            "view_name": "global_customers",
            "sources": [
                {"catalog": "postgres", "schema": "public", "table": "users", "alias": "pg"},
                {"catalog": "mongo", "schema": "testdb", "table": "customers", "alias": "mongo"},
                {"catalog": "mysql", "schema": "app", "table": "users", "alias": "mysql"}
            ],
            "matches": [
                {
                    "global": "email",
                    "mappings": [
                        {"source": "pg", "column": "email"},
                        {"source": "mongo", "column": "email"},
                        {"source": "mysql", "column": "email"}
                    ]
                }
            ],
            "join_keys": [
                {"source": "pg", "column": "id"},
                {"source": "mongo", "column": "_id"},
                {"source": "mysql", "column": "user_id"}
            ],
            "fusion_type": "join"  # or "union"
        }
        ```
    """

    view_name: str = Field(..., description="Name for the view")
    sources: list[dict[str, str]] = Field(
        ...,
        min_length=2,
        description="List of source definitions: [{catalog, schema, table, alias}]",
    )
    matches: list[dict[str, Any]] = Field(
        ...,
        description="List of column matches across all sources",
    )
    join_keys: list[dict[str, str]] | None = Field(
        None,
        description="Join key columns for each source (required for JOIN fusion)",
    )
    fusion_type: str = Field(
        "join",
        description="Fusion type: 'join' for vertical partitioning, 'union' for horizontal",
    )
    enable_type_coercion: bool = Field(
        True,
        description="Enable type coercion for UNION ALL scenarios",
    )


class MultiSourceMatchRequest(BaseModel):
    """Request model for matching schemas across 3+ sources."""

    sources: list[dict[str, str]] = Field(
        ...,
        min_length=2,
        description="List of source table definitions",
    )
    threshold: float | None = Field(None, ge=0.0, le=1.0, description="Confidence threshold")
    type_aware: bool | None = Field(None, description="Enable type-aware matching")
    auto_detect_join_keys: bool | None = Field(
        None,
        description="Automatically detect join keys across sources",
    )

    @model_validator(mode="before")
    @classmethod
    def apply_settings_defaults(cls, data: Any) -> Any:
        """Apply user settings as defaults for unspecified fields."""
        if isinstance(data, dict):
            if data.get("threshold") is None:
                data["threshold"] = get_preference("preferences.default_threshold", 0.8)
            if data.get("type_aware") is None:
                data["type_aware"] = get_preference("preferences.type_aware_matching", True)
            if data.get("auto_detect_join_keys") is None:
                data["auto_detect_join_keys"] = get_preference(
                    "preferences.auto_detect_join_keys", True
                )
        return data


class MultiSourceMatchResponse(BaseModel):
    """Response model for multi-source schema matching."""

    sources: list[dict[str, str]]
    matches: list[dict[str, Any]]
    match_count: int
    threshold: float
    detected_join_keys: list[dict[str, str]] | None = None
