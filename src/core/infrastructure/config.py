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
    query_cache_backend: str = "memory"  # Cache backend: "memory" or "redis"
    query_cache_ttl: int = 300  # Query cache TTL in seconds (5 minutes)
    query_cache_max_size: int = 1000  # Maximum number of cached queries (for memory backend)

    # Redis Configuration (for cache backend)
    redis_host: str = "localhost"  # Redis host
    redis_port: int = 6379  # Redis port
    redis_db: int = 0  # Redis database number
    redis_password: str = ""  # Redis password (empty = no password)
    redis_socket_connect_timeout: int = 3  # Redis connection timeout in seconds

    # PostgreSQL Configuration (for health checks)
    postgres_host: str = "localhost"  # PostgreSQL host
    postgres_port: int = 5432  # PostgreSQL port
    postgres_user: str = "postgres"  # PostgreSQL user
    postgres_password: str = "postgres"  # PostgreSQL password
    postgres_database: str = "postgres"  # PostgreSQL database name

    # MongoDB Configuration (for health checks)
    mongo_host: str = "localhost"  # MongoDB host
    mongo_port: int = 27017  # MongoDB port
    mongo_user: str = "trino"  # MongoDB username
    mongo_password: str = "trino"  # MongoDB password
    mongo_auth_source: str = "admin"  # MongoDB authentication database

    # Rate Limiting Configuration
    rate_limit_enabled: bool = True  # Enable rate limiting
    rate_limit_per_minute: int = 60  # Requests per minute per IP

    # Authentication Configuration
    api_key_enabled: bool = False  # Enable API key authentication (set to True in production)
    api_key: str = ""  # API key for authentication (set via SCHEMAFUSION_API_KEY env var)

    # Query Configuration
    query_timeout_seconds: int = 300  # Maximum query execution time in seconds (5 minutes)
    query_timeout_enabled: bool = True  # Enable query timeout

    # Query Validation Configuration
    query_validation_enabled: bool = True  # Enable enhanced query validation
    query_require_select: bool = True  # Require queries to be SELECT statements only
    query_max_joins: int | None = 10  # Maximum number of JOINs allowed (None = no limit)
    query_max_subqueries: int | None = 5  # Maximum number of subqueries allowed (None = no limit)
    query_max_unions: int | None = (
        10  # Maximum number of UNION operations allowed (None = no limit)
    )
    query_max_tables: int | None = 20  # Maximum number of tables allowed (None = no limit)
    query_max_length: int | None = 100000  # Maximum query length in characters (None = no limit)

    # Request Configuration
    max_request_size_mb: int = 10  # Maximum request body size in MB

    # CORS Configuration
    cors_enabled: bool = False  # Enable CORS (set to True if web frontend needed)
    cors_origins: list[str] = ["*"]  # Allowed CORS origins (use ["*"] for all, or specific origins)

    # Cube.js Configuration
    cubejs_port: int = 4000  # Cube.js API port
    cubejs_enabled: bool = True  # Enable Cube.js integration
    cubejs_api_secret: str = (
        "your-secret-key-change-in-production"  # Cube.js API secret for JWT signing
    )

    # Docker Socket Access (Security Risk - Development Only)
    # WARNING: Enabling this grants root-level access to the host system
    # Should be False in production environments
    docker_socket_enabled: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# Global settings instance
settings = Settings()
