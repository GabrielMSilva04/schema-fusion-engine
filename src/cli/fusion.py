"""Fusion view CLI commands."""

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from src.core.discovery.discovery import list_tables
from src.core.fusion.fusion import generate_fusion_from_matches, update_fusion_view
from src.core.fusion.fusion_persistence import (
    delete_fusion_view,
    get_fusion_view,
    list_fusion_views,
)
from src.core.fusion.view_management import drop_trino_view
from src.core.infrastructure.config import settings
from src.core.matching.matching import match_tables

console = Console()

# Help text constants
HELP_CATALOG_NAME = "Catalog name"
HELP_SCHEMA_NAME = "Schema name"


def register_fusion_commands(app: typer.Typer) -> None:
    """Register fusion view commands with the CLI app."""

    @app.command("fuse")
    def create_fusion_view(
        view_name: str = typer.Option(..., help="Name for the fusion view"),
        source_a_catalog: str = typer.Option(..., help="Source A catalog"),
        source_a_schema: str = typer.Option(..., help="Source A schema"),
        source_a_table: str = typer.Option(..., help="Source A table"),
        source_b_catalog: str = typer.Option(..., help="Source B catalog"),
        source_b_schema: str = typer.Option(..., help="Source B schema"),
        source_b_table: str = typer.Option(..., help="Source B table"),
        matches_file: str = typer.Option(
            None,
            "--matches-file",
            "-m",
            help="Path to JSON file with matches (from match command). If not provided, will auto-match.",
        ),
        threshold: float = typer.Option(
            0.8,
            help="Confidence threshold for auto-matching (used if matches-file not provided)",
        ),
        join_key_a: str = typer.Option("id", help="Join key column in source A"),
        join_key_b: str = typer.Option("_id", help="Join key column in source B"),
    ) -> None:
        """
        Create a federated view that combines data from multiple sources.

        If --matches-file is not provided, will automatically run schema matching.
        The matches file should contain a JSON array of match objects:
        [{"source_col": "email", "target_col": "email", "confidence": 1.0}, ...]
        """
        try:
            source_a = {
                "catalog": source_a_catalog,
                "schema": source_a_schema,
                "table": source_a_table,
            }
            source_b = {
                "catalog": source_b_catalog,
                "schema": source_b_schema,
                "table": source_b_table,
            }

            # Load or generate matches
            if matches_file:
                console.print(f"[bold blue]Loading matches from:[/bold blue] {matches_file}\n")
                try:
                    with open(matches_file) as f:
                        matches = json.load(f)
                except FileNotFoundError:
                    console.print(
                        f"\n[bold red]✗ Error:[/bold red] Matches file not found: {matches_file}\n",
                    )
                    raise typer.Exit(1)
            else:
                console.print(
                    f"[bold blue]Auto-matching schemas:[/bold blue] "
                    f"{source_a_catalog}.{source_a_schema}.{source_a_table} ↔ "
                    f"{source_b_catalog}.{source_b_schema}.{source_b_table}\n",
                )
                match_result = match_tables(
                    catalog_a=source_a_catalog,
                    schema_a=source_a_schema,
                    table_a=source_a_table,
                    catalog_b=source_b_catalog,
                    schema_b=source_b_schema,
                    table_b=source_b_table,
                    threshold=threshold,
                )
                matches = match_result["matches"]
                console.print(
                    f"[bold green]✓ Found {len(matches)} matches[/bold green]\n",
                )

            console.print(
                f"[bold blue]Creating fusion view:[/bold blue] {view_name}\n",
            )

            result = generate_fusion_from_matches(
                view_name=view_name,
                matches=matches,
                source_a=source_a,
                source_b=source_b,
                join_key_a=join_key_a,
                join_key_b=join_key_b,
            )

            if result["status"] == "error":
                console.print(f"\n[bold red]✗ Error:[/bold red] {result['message']}\n")
                raise typer.Exit(1)

            console.print("[bold green]✓ View created successfully[/bold green]")
            console.print(f"\nSQL:\n{result['sql']}\n")
        except typer.Exit:
            raise
        except Exception as exc:
            console.print(f"\n[bold red]✗ Error:[/bold red] {exc}\n")
            raise typer.Exit(1)

    @app.command("list")
    def list_views_cmd(
        catalog: str = typer.Option(None, "--catalog", "-c", help=HELP_CATALOG_NAME),
        schema: str = typer.Option(None, "--schema", "-s", help=HELP_SCHEMA_NAME),
    ) -> None:
        """List all fusion views."""
        try:
            catalog = catalog or settings.view_catalog
            schema = schema or settings.view_schema

            console.print(f"\n[bold blue]Fusion Views:[/bold blue] {catalog}.{schema}\n")

            views = list_tables(catalog, schema)

            if not views:
                console.print(f"[yellow]No views found in '{catalog}.{schema}'[/yellow]\n")
                sys.exit(0)

            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("View Name", style="cyan", no_wrap=True)

            for view in views:
                if isinstance(view, dict):
                    view_name = view.get("name", view.get("table_name", "unknown"))
                else:
                    view_name = str(view)
                table.add_row(view_name)

            console.print(table)
            console.print(f"\nTotal: {len(views)} view(s)\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("show")
    def show_view_cmd(
        view_name: str = typer.Argument(..., help="View name"),
        catalog: str = typer.Option(None, "--catalog", "-c", help=HELP_CATALOG_NAME),
        schema: str = typer.Option(None, "--schema", "-s", help=HELP_SCHEMA_NAME),
    ) -> None:
        """Show details of a fusion view (from persistence if available)."""
        try:
            # Try to get from persistence first
            view = get_fusion_view(view_name)

            if view:
                console.print(f"\n[bold blue]Fusion View:[/bold blue] {view_name}\n")
                console.print(f"Type: {view.get('fusion_type', 'unknown')}")
                console.print(f"Sources: {view.get('source_count', 0)}")
                console.print(f"Catalog: {view.get('view_catalog', 'unknown')}")
                console.print(f"Schema: {view.get('view_schema', 'unknown')}")
                if view.get("view_sql"):
                    console.print(f"\nSQL:\n{view['view_sql']}\n")
            else:
                console.print(f"[yellow]View '{view_name}' not found in persistence[/yellow]\n")
                console.print("Note: View may exist in Trino but metadata not persisted\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("delete")
    def delete_view_cmd(
        view_name: str = typer.Argument(..., help="View name to delete"),
        catalog: str = typer.Option(None, "--catalog", "-c", help=HELP_CATALOG_NAME),
        schema: str = typer.Option(None, "--schema", "-s", help=HELP_SCHEMA_NAME),
        drop_view: bool = typer.Option(True, "--drop-view/--no-drop-view", help="Drop Trino view"),
    ) -> None:
        """Delete a fusion view."""
        try:
            catalog = catalog or settings.view_catalog
            schema = schema or settings.view_schema
            view_ref = f"{catalog}.{schema}.{view_name}"

            console.print(f"\n[bold blue]Deleting fusion view:[/bold blue] {view_ref}\n")

            # Delete from persistence
            result = delete_fusion_view(view_name)
            if result["status"] == "error":
                console.print(f"[yellow]Warning:[/yellow] {result['message']}")

            # Drop Trino view if requested
            if drop_view:
                try:
                    drop_trino_view(view_name, catalog, schema)
                    console.print(f"[green]✓ Dropped Trino view:[/green] {view_ref}")
                except Exception as exc:
                    console.print(f"[yellow]Warning:[/yellow] Failed to drop Trino view: {exc}")

            console.print("[bold green]✓ Fusion view deleted[/bold green]\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("update")
    def update_view_cmd(
        view_name: str = typer.Argument(..., help="View name to update"),
        definition_file: str = typer.Option(
            ...,
            "--definition",
            "-d",
            help="Path to JSON file with updated view definition (same format as create)",
        ),
    ) -> None:
        """Update an existing fusion view with new configuration."""
        try:
            console.print(f"\n[bold blue]Updating fusion view:[/bold blue] {view_name}\n")

            # Get existing view to extract sources
            existing_view = get_fusion_view(view_name)
            if not existing_view:
                console.print(
                    f"[bold red]✗ Error:[/bold red] View '{view_name}' not found in persistence\n"
                )
                console.print("Note: Use 'fuse' command to create a new view\n")
                sys.exit(1)

            # Load new definition
            with open(definition_file) as f:
                view_data = json.load(f)

            # Extract sources from existing view
            sources = existing_view.get("sources", [])
            if len(sources) < 2:
                console.print(
                    "[bold red]✗ Error:[/bold red] View does not have 2 sources for update\n"
                )
                sys.exit(1)

            source_a = sources[0]
            source_b = sources[1]

            # Convert matches to mappings format
            matches = view_data.get("matches", [])
            mappings = []
            for match in matches:
                mappings.append(
                    {
                        "global": match.get("source_col"),
                        "source_a": match.get("source_col"),
                        "source_b": match.get("target_col"),
                    }
                )

            # Generate join condition from join keys
            join_keys = existing_view.get("join_keys", [])
            join_condition = None
            if join_keys:
                # Use first join key pair
                join_key = join_keys[0]
                join_key_a = join_key.get("source_a_key", "id")
                join_key_b = join_key.get("source_b_key", "_id")
                join_condition = f"p.{join_key_a} = m.{join_key_b}"

            result = update_fusion_view(
                view_name=view_name,
                mappings=mappings,
                source_a=source_a,
                source_b=source_b,
                join_condition=join_condition,
            )

            if result["status"] == "error":
                console.print(f"[bold red]✗ Error:[/bold red] {result['message']}\n")
                sys.exit(1)

            console.print(f"[bold green]✓ {result['message']}[/bold green]")
            if result.get("sql"):
                console.print(f"\nSQL:\n{result['sql']}\n")
        except FileNotFoundError:
            console.print(f"[bold red]✗ Error:[/bold red] File not found: {definition_file}\n")
            sys.exit(1)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("global-schemas")
    def list_global_schemas_cmd() -> None:
        """List all persisted global schemas (fusion views)."""
        try:
            console.print("\n[bold blue]Global Schemas (Persisted Fusion Views)[/bold blue]\n")

            views = list_fusion_views()

            if not views:
                console.print("[yellow]No global schemas found[/yellow]\n")
                sys.exit(0)

            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("View Name", style="cyan", no_wrap=True)
            table.add_column("Type", style="green")
            table.add_column("Sources", justify="right", style="yellow")
            table.add_column("Catalog.Schema", style="white")

            for view in views:
                view_name = view.get("view_name", "unknown")
                fusion_type = view.get("fusion_type", "unknown")
                source_count = view.get("source_count", 0)
                catalog = view.get("view_catalog", "unknown")
                schema = view.get("view_schema", "unknown")
                table.add_row(view_name, fusion_type, str(source_count), f"{catalog}.{schema}")

            console.print(table)
            console.print(f"\nTotal: {len(views)} global schema(s)\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)
