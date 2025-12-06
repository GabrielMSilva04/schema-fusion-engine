"""CLI modules for SchemaFusion configuration management."""

import typer

from src.cli import fusion, health, matching, system

# Create main CLI app
app = typer.Typer(help="SchemaFusion Configuration Manager CLI")

# Register command groups
health.register_health_commands(app)
system.register_system_commands(app)
matching.register_matching_commands(app)
fusion.register_fusion_commands(app)


def main() -> None:
    """Main CLI entry point."""
    app()


if __name__ == "__main__":
    main()

