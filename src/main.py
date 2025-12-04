from fastapi import FastAPI


def create_app() -> FastAPI:
    """
    Factory for the SchemaFusion headless API.

    This will later orchestrate query planning, source selection, and
    execution against Trino and underlying data sources.
    """
    app = FastAPI(
        title="SchemaFusion Headless API",
        version="0.1.0",
        description="Middleware layer for EasyBDI 2.0-style data virtualization and federation.",
    )

    @app.get("/health", tags=["system"])
    async def health() -> dict:
        return {"status": "ok", "service": "schemafusion-api"}

    @app.get("/fusion/catalogs", tags=["fusion"])
    async def list_catalogs() -> dict:
        """
        Placeholder endpoint; in the next iterations this will query Trino
        to expose available catalogs/sources to clients.
        """
        return {"catalogs": [], "status": "not_implemented"}

    return app


app = create_app()


