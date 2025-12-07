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

    # Performance Configuration
    connection_pool_size: int = 5  # Size of Trino connection pool
    query_cache_enabled: bool = True  # Enable query result caching
    query_cache_ttl: int = 300  # Query cache TTL in seconds (5 minutes)
    query_cache_max_size: int = 1000  # Maximum number of cached queries

    # Rate Limiting Configuration
    rate_limit_enabled: bool = True  # Enable rate limiting
    rate_limit_per_minute: int = 60  # Requests per minute per IP

    # Authentication Configuration
    api_key_enabled: bool = False  # Enable API key authentication (set to True in production)
    api_key: str = ""  # API key for authentication (set via SCHEMAFUSION_API_KEY env var)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# Global settings instance
settings = Settings()
