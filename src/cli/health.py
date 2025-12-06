"""Health check CLI commands."""

import sys

import typer
from rich.console import Console
from rich.table import Table

from src.core.health_check import check_all

console = Console()


def register_health_commands(app: typer.Typer) -> None:
    """Register health check commands with the CLI app."""

    @app.command("check")
    def check_environment() -> None:
        """
        Validate connectivity to Trino, Postgres, MongoDB, and Redis.

        Performs health checks on all SchemaFusion services and reports
        their status and configuration.
        """
        console.print("\n[bold blue]SchemaFusion Environment Check[/bold blue]\n")

        results = check_all()

        # Create a table for results
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Service", style="cyan", no_wrap=True)
        table.add_column("Status", justify="center")
        table.add_column("Details", style="white")

        # Add service checks
        for service_name in ["trino", "postgres", "mongodb", "redis"]:
            service_result = results[service_name]
            status_icon = "✅" if service_result["healthy"] else "❌"
            status_text = (
                "[green]OK[/green]" if service_result["healthy"] else "[red]FAIL[/red]"
            )
            table.add_row(
                service_name.upper(),
                f"{status_icon} {status_text}",
                service_result["message"],
            )

        console.print(table)

        # Overall status
        overall = results["overall"]
        if overall["healthy"]:
            console.print(
                f"\n[bold green]✓ All services are healthy[/bold green] "
                f"(checked in {overall['check_duration_ms']}ms)\n",
            )
            sys.exit(0)
        else:
            console.print(
                f"\n[bold red]✗ Some services are unhealthy[/bold red] "
                f"(checked in {overall['check_duration_ms']}ms)\n",
            )
            sys.exit(1)

