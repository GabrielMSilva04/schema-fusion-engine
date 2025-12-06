"""Configuration management for SchemaFusion."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Trino Configuration
    trino_host: str = "localhost"
    trino_port: int = 8080
    trino_user: str = "schemafusion"

    # FastAPI Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True

    # Logging
    log_level: str = "INFO"
    log_format: str = "text"  # "text" or "json"

    # View Catalog Configuration
    view_catalog: str = "memory"  # Catalog for storing fusion views
    view_schema: str = "default"  # Schema for storing fusion views

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# Global settings instance
settings = Settings()

