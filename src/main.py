from fastapi import FastAPI

from src.api import discovery, fusion, matching, query, system
from src.core.logging_config import setup_logging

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
        version="0.1.0",
        description="Middleware layer for EasyBDI 2.0-style data virtualization and federation.",
    )

    # Register routers
    app.include_router(system.router)
    app.include_router(discovery.router)
    app.include_router(matching.router)
    app.include_router(fusion.router)
    app.include_router(query.router)

    return app


app = create_app()


