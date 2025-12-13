"""Connector management CLI commands."""

import json

import typer
from rich.console import Console
from rich.table import Table

from src.core.infrastructure.connectors import (
    disable_connector,
    enable_connector,
    get_connector_config,
    list_connectors,
    update_connector,
)

console = Console()


def register_connector_commands(app: typer.Typer) -> None:
    """Register connector management commands with the CLI app."""

    @app.command("list")
    def list_connectors_cmd() -> None:
        """List all available connectors and their status."""
        console.print("\n[bold blue]Available Connectors[/bold blue]\n")

        try:
            connectors = list_connectors()

            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("Name", style="cyan", no_wrap=True)
            table.add_column("Status", justify="center")
            table.add_column("Description", style="white")
            table.add_column("Required", justify="center")

            for conn in connectors:
                status_icon = "✅ Enabled" if conn["enabled"] else "❌ Disabled"
                status_style = "[green]" if conn["enabled"] else "[red]"
                required_text = "Yes" if conn["required"] else "No"

                table.add_row(
                    conn["name"],
                    f"{status_style}{status_icon}[/{status_style}]",
                    conn["description"],
                    required_text,
                )

            console.print(table)
            console.print(f"\nTotal: {len(connectors)} connectors\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)

    @app.command("show")
    def show_connector(
        connector_name: str = typer.Argument(..., help="Connector name (e.g., mysql, redis)"),
    ) -> None:
        """Show configuration for a specific connector."""
        try:
            config = get_connector_config(connector_name)

            console.print(f"\n[bold blue]Connector: {config['name']}[/bold blue]\n")
            console.print(
                f"Status: {'[green]Enabled[/green]' if config['enabled'] else '[red]Disabled[/red]'}\n"
            )
            console.print("[bold]Properties:[/bold]")
            console.print(json.dumps(config["properties"], indent=2))
            console.print()
        except ValueError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)

    @app.command("enable")
    def enable_connector_cmd(
        connector_name: str = typer.Argument(..., help="Connector name to enable"),
        properties_file: str = typer.Option(
            None,
            "--properties",
            "-p",
            help="Path to JSON file with connector properties (optional)",
        ),
    ) -> None:
        """Enable a connector by creating its properties file."""
        try:
            properties = None
            if properties_file:
                with open(properties_file) as f:
                    properties = json.load(f)

            result = enable_connector(connector_name, properties)

            console.print(f"[green]✓ {result['message']}[/green]")
            if result["restart_required"]:
                console.print(
                    "[yellow]⚠ Trino needs to be restarted for changes to take effect[/yellow]"
                )
        except ValueError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)

    @app.command("disable")
    def disable_connector_cmd(
        connector_name: str = typer.Argument(..., help="Connector name to disable"),
    ) -> None:
        """Disable a connector by removing its properties file."""
        try:
            result = disable_connector(connector_name)

            console.print(f"[green]✓ {result['message']}[/green]")
            if result["restart_required"]:
                console.print(
                    "[yellow]⚠ Trino needs to be restarted for changes to take effect[/yellow]"
                )
        except ValueError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)

    @app.command("update")
    def update_connector_cmd(
        connector_name: str = typer.Argument(..., help="Connector name to update"),
        properties_file: str = typer.Option(
            ...,
            "--properties",
            "-p",
            help="Path to JSON file with connector properties to update",
        ),
    ) -> None:
        """Update connector properties."""
        try:
            with open(properties_file) as f:
                properties = json.load(f)

            result = update_connector(connector_name, properties)

            console.print(f"[green]✓ {result['message']}[/green]")
            if result["restart_required"]:
                console.print(
                    "[yellow]⚠ Trino needs to be restarted for changes to take effect[/yellow]"
                )
        except ValueError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(1)
