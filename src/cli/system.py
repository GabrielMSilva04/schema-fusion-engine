"""System CLI commands."""

import typer
from rich.console import Console

console = Console()


def register_system_commands(app: typer.Typer) -> None:
    """Register system commands with the CLI app."""

    @app.command("version")
    def version() -> None:
        """Print SchemaFusion middleware version."""
        console.print("SchemaFusion CLI version 0.1.0")

