"""CLI modules for SchemaFusion configuration management."""

import typer

from src.cli import (
    cache,
    connectors,
    discovery,
    fusion,
    health,
    matching,
    query,
    star_schema,
    system,
)

# Create main CLI app
app = typer.Typer(help="SchemaFusion Configuration Manager CLI")

# Register command groups
health.register_health_commands(app)
system.register_system_commands(app)
matching.register_matching_commands(app)
fusion.register_fusion_commands(app)

# Register connector management commands
connector_app = typer.Typer(help="Manage Trino connectors")
connectors.register_connector_commands(connector_app)
app.add_typer(connector_app, name="connector", help="Connector management commands")

# Register query execution commands
query_app = typer.Typer(help="Execute SQL queries")
query.register_query_commands(query_app)
app.add_typer(query_app, name="query", help="Query execution commands")

# Register discovery commands
discovery_app = typer.Typer(help="Discover catalogs, schemas, and tables")
discovery.register_discovery_commands(discovery_app)
app.add_typer(discovery_app, name="discover", help="Schema discovery commands")

# Register cache management commands
cache_app = typer.Typer(help="Manage query cache")
cache.register_cache_commands(cache_app)
app.add_typer(cache_app, name="cache", help="Cache management commands")

# Register star schema commands
star_schema_app = typer.Typer(help="Manage star schemas")
star_schema.register_star_schema_commands(star_schema_app)
app.add_typer(star_schema_app, name="star-schema", help="Star schema commands")


def main() -> None:
    """Main CLI entry point."""
    app()


if __name__ == "__main__":
    main()
