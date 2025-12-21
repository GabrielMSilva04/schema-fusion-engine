"""Cache management CLI commands."""

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from src.core.query.query_cache import query_cache

console = Console()

# Warning messages
WARNING_CACHE_NOT_ENABLED = "[yellow]Cache is not enabled[/yellow]\n"


def register_cache_commands(app: typer.Typer) -> None:
    """Register cache management commands with the CLI app."""

    @app.command("clear")
    def clear_cache_cmd() -> None:
        """Clear all cached query results."""
        try:
            if not query_cache:
                console.print("[yellow]Cache is not enabled[/yellow]\n")
                sys.exit(0)

            console.print("\n[bold blue]Clearing query cache...[/bold blue]\n")

            cache_stats = query_cache.stats()
            cache_backend = cache_stats.get("backend", "unknown")

            query_cache.clear()

            console.print("[bold green]✓ Cache cleared successfully[/bold green]")
            console.print(f"Backend: {cache_backend}\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("stats")
    def get_cache_stats_cmd(
        output: str = typer.Option(None, "--output", "-o", help="Output file path (JSON format)"),
    ) -> None:
        """Get detailed statistics about the query cache."""
        try:
            if not query_cache:
                console.print("[yellow]Cache is not enabled[/yellow]\n")
                sys.exit(0)

            console.print("\n[bold blue]Cache Statistics[/bold blue]\n")

            stats = query_cache.stats()

            if output:
                with open(output, "w") as f:
                    json.dump(stats, f, indent=2)
                console.print(f"[green]✓ Statistics saved to:[/green] {output}\n")
            else:
                # Display as table
                table = Table(show_header=True, header_style="bold magenta")
                table.add_column("Metric", style="cyan", no_wrap=True)
                table.add_column("Value", style="green")

                for key, value in stats.items():
                    if isinstance(value, dict):
                        # Nested dict (e.g., redis connection info)
                        table.add_row(key, json.dumps(value, indent=2))
                    else:
                        table.add_row(key, str(value))

                console.print(table)
                console.print()
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("invalidate")
    def invalidate_cache_cmd(
        catalog: str = typer.Option(None, "--catalog", "-c", help="Catalog name to invalidate"),
        schema: str = typer.Option(None, "--schema", "-s", help="Schema name to invalidate"),
    ) -> None:
        """Invalidate cache entries by pattern."""
        try:
            if not query_cache:
                console.print("[yellow]Cache is not enabled[/yellow]\n")
                sys.exit(0)

            if not catalog and not schema:
                console.print(
                    "[bold red]✗ Error:[/bold red] At least one of --catalog or --schema must be specified\n"
                )
                sys.exit(1)

            console.print("\n[bold blue]Invalidating cache...[/bold blue]\n")

            cache_stats = query_cache.stats()
            cache_backend = cache_stats.get("backend", "unknown")

            # For now, pattern-based invalidation clears all cache
            # (full implementation would require pattern matching in cache backends)
            query_cache.clear()

            console.print("[bold green]✓ Cache invalidated[/bold green]")
            console.print(f"Backend: {cache_backend}")
            if catalog:
                console.print(f"Catalog: {catalog}")
            if schema:
                console.print(f"Schema: {schema}")
            console.print()
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)
