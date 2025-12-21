"""Schema discovery CLI commands."""

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from src.core.discovery.discovery import (
    get_table_info,
    list_catalogs,
    list_schemas,
    list_tables,
)

console = Console()

# Style constants
HEADER_STYLE = "bold magenta"

# Help text constants
HELP_CATALOG_NAME = "Catalog name"


def register_discovery_commands(app: typer.Typer) -> None:
    """Register discovery commands with the CLI app."""

    @app.command("catalogs")
    def list_catalogs_cmd() -> None:
        """List all available catalogs (data sources) in Trino."""
        try:
            console.print("\n[bold blue]Available Catalogs[/bold blue]\n")

            catalogs = list_catalogs()

            if not catalogs:
                console.print("[yellow]No catalogs found[/yellow]\n")
                sys.exit(0)

            table = Table(show_header=True, header_style=HEADER_STYLE)
            table.add_column("Catalog", style="cyan", no_wrap=True)

            for catalog in catalogs:
                table.add_row(catalog)

            console.print(table)
            console.print(f"\nTotal: {len(catalogs)} catalog(s)\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("schemas")
    def list_schemas_cmd(
        catalog: str = typer.Argument(..., help=HELP_CATALOG_NAME),
    ) -> None:
        """List all schemas for a specific catalog."""
        try:
            console.print(f"\n[bold blue]Schemas in catalog:[/bold blue] {catalog}\n")

            schemas = list_schemas(catalog)

            if not schemas:
                console.print(f"[yellow]No schemas found in catalog '{catalog}'[/yellow]\n")
                sys.exit(0)

            table = Table(show_header=True, header_style=HEADER_STYLE)
            table.add_column("Schema", style="cyan", no_wrap=True)

            for schema in schemas:
                table.add_row(schema)

            console.print(table)
            console.print(f"\nTotal: {len(schemas)} schema(s)\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("tables")
    def list_tables_cmd(
        catalog: str = typer.Argument(..., help=HELP_CATALOG_NAME),
        schema: str = typer.Argument(..., help="Schema name"),
        output: str = typer.Option(None, "--output", "-o", help="Output file path (JSON format)"),
    ) -> None:
        """List all tables in a specific catalog and schema."""
        try:
            console.print(f"\n[bold blue]Tables in:[/bold blue] {catalog}.{schema}\n")

            tables = list_tables(catalog, schema)

            if not tables:
                console.print(f"[yellow]No tables found in '{catalog}.{schema}'[/yellow]\n")
                sys.exit(0)

            # Prepare output data
            output_data = {
                "catalog": catalog,
                "schema": schema,
                "tables": tables,
                "count": len(tables),
            }

            if output:
                # Save to JSON file
                with open(output, "w") as f:
                    json.dump(output_data, f, indent=2)
                console.print(f"[green]✓ Results saved to:[/green] {output}\n")
            else:
                # Display as table
                table = Table(show_header=True, header_style=HEADER_STYLE)
                table.add_column("Table Name", style="cyan", no_wrap=True)

                # Tables can be strings or dicts
                for table_info in tables:
                    if isinstance(table_info, dict):
                        table_name = table_info.get("name", table_info.get("table_name", "unknown"))
                    else:
                        table_name = str(table_info)
                    table.add_row(table_name)

                console.print(table)
                console.print(f"\nTotal: {len(tables)} table(s)\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("table")
    def get_table_info_cmd(
        catalog: str = typer.Argument(..., help=HELP_CATALOG_NAME),
        schema: str = typer.Argument(..., help="Schema name"),
        table: str = typer.Argument(..., help="Table name"),
        output: str = typer.Option(None, "--output", "-o", help="Output file path (JSON format)"),
    ) -> None:
        """Get detailed information about a specific table."""
        try:
            console.print(
                f"\n[bold blue]Table Information:[/bold blue] {catalog}.{schema}.{table}\n"
            )

            table_info = get_table_info(catalog, schema, table)

            if output:
                # Save to JSON file
                with open(output, "w") as f:
                    json.dump(table_info, f, indent=2)
                console.print(f"[green]✓ Results saved to:[/green] {output}\n")
            else:
                # Display information
                console.print(f"[bold]Catalog:[/bold] {catalog}")
                console.print(f"[bold]Schema:[/bold] {schema}")
                console.print(f"[bold]Table:[/bold] {table}\n")

                columns = table_info.get("columns", [])
                if columns:
                    console.print(f"[bold]Columns ({len(columns)}):[/bold]\n")

                    col_table = Table(show_header=True, header_style=HEADER_STYLE)
                    col_table.add_column("Name", style="cyan", no_wrap=True)
                    col_table.add_column("Type", style="green", no_wrap=True)
                    col_table.add_column("Comment", style="white")

                    for col in columns:
                        col_name = col.get("name", "unknown")
                        col_type = col.get("type", "unknown")
                        col_comment = col.get("comment", "")
                        col_table.add_row(col_name, col_type, col_comment)

                    console.print(col_table)
                else:
                    console.print("[yellow]No column information available[/yellow]")

                console.print()
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)
