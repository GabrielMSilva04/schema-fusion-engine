from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import discovery, fusion, matching, query, system
from src.core.config import settings
from src.core.logging_config import setup_logging
from src.core.middleware import RequestIDMiddleware
from src.core.rate_limit import RateLimitMiddleware
from src.core.request_limit import RequestSizeLimitMiddleware

# Setup logging
setup_logging()


def create_app() -> FastAPI:
    """
    Factory for the SchemaFusion headless API.

    This orchestrates query planning, source selection, and
    execution against Trino and underlying data sources.
    """
    app = FastAPI(
        title="SchemaFusion Headless API",
        version="0.9.0",
        description="Middleware layer for EasyBDI 2.0-style data virtualization and federation.",
    )

    # Add CORS middleware (if enabled) - should be first
    if settings.cors_enabled:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Add request size limiting middleware
    app.add_middleware(
        RequestSizeLimitMiddleware,
        max_size_mb=settings.max_request_size_mb,
    )

    # Add middleware for request ID tracking
    app.add_middleware(RequestIDMiddleware)

    # Add rate limiting middleware
    if settings.rate_limit_enabled:
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=settings.rate_limit_per_minute,
        )

    # Add Prometheus metrics
    try:
        from prometheus_fastapi_instrumentator import Instrumentator

        instrumentator = Instrumentator()
        instrumentator.instrument(app).expose(app)
    except ImportError:
        # Prometheus instrumentation is optional
        pass

    # Register routers
    app.include_router(system.router)
    app.include_router(discovery.router)
    app.include_router(matching.router)
    app.include_router(fusion.router)
    app.include_router(query.router)

    return app


app = create_app()
