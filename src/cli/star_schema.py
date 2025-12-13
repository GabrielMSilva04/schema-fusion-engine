"""Star schema CLI commands."""

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from src.core.fusion.star_schema import (
    create_star_schema,
    delete_star_schema,
    generate_star_schema_query,
    get_star_schema,
    list_star_schemas,
)

console = Console()


def register_star_schema_commands(app: typer.Typer) -> None:
    """Register star schema commands with the CLI app."""

    @app.command("create")
    def create_star_schema_cmd(
        definition_file: str = typer.Argument(
            ..., help="Path to JSON file with star schema definition"
        ),
    ) -> None:
        """Create a star schema with fact table and dimensions."""
        try:
            console.print(
                f"\n[bold blue]Creating star schema from:[/bold blue] {definition_file}\n"
            )

            with open(definition_file) as f:
                star_schema_data = json.load(f)

            result = create_star_schema(star_schema_data)

            if result["status"] == "error":
                console.print(f"[bold red]✗ Error:[/bold red] {result['message']}\n")
                sys.exit(1)

            console.print(f"[bold green]✓ {result['message']}[/bold green]")
            if result.get("sql"):
                console.print(f"\nSQL:\n{result['sql']}\n")
        except FileNotFoundError:
            console.print(f"[bold red]✗ Error:[/bold red] File not found: {definition_file}\n")
            sys.exit(1)
        except json.JSONDecodeError as exc:
            console.print(f"[bold red]✗ Error:[/bold red] Invalid JSON: {exc}\n")
            sys.exit(1)
        except Exception as exc:
            console.print(f"[bold red]✗ Error:[/bold red] {exc}\n")
            sys.exit(1)

    @app.command("list")
    def list_star_schemas_cmd() -> None:
        """List all created star schemas."""
        try:
            console.print("\n[bold blue]Star Schemas[/bold blue]\n")

            schemas = list_star_schemas()

            if not schemas:
                console.print("[yellow]No star schemas found[/yellow]\n")
                sys.exit(0)

            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("Name", style="cyan", no_wrap=True)
            table.add_column("Fact Table", style="green")
            table.add_column("Dimensions", justify="right", style="yellow")

            for schema in schemas:
                name = schema.get("name", "unknown")
                fact_table = schema.get("fact_table", {}).get("name", "unknown")
                dimensions = schema.get("dimensions", [])
                dim_count = len(dimensions)

                table.add_row(name, fact_table, str(dim_count))

            console.print(table)
            console.print(f"\nTotal: {len(schemas)} star schema(s)\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("show")
    def show_star_schema_cmd(
        star_schema_name: str = typer.Argument(..., help="Star schema name"),
        output: str = typer.Option(None, "--output", "-o", help="Output file path (JSON format)"),
    ) -> None:
        """Get star schema definition by name."""
        try:
            console.print(f"\n[bold blue]Star Schema:[/bold blue] {star_schema_name}\n")

            schema = get_star_schema(star_schema_name)

            if not schema:
                console.print(
                    f"[bold red]✗ Error:[/bold red] Star schema '{star_schema_name}' not found\n"
                )
                sys.exit(1)

            if output:
                with open(output, "w") as f:
                    json.dump(schema, f, indent=2)
                console.print(f"[green]✓ Schema saved to:[/green] {output}\n")
            else:
                console.print(json.dumps(schema, indent=2))
                console.print()
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("query")
    def query_star_schema_cmd(
        star_schema_name: str = typer.Argument(..., help="Star schema name"),
        measures: str = typer.Option(
            ..., "--measures", "-m", help="Comma-separated list of measures"
        ),
        dimensions: str = typer.Option(
            None, "--dimensions", "-d", help="Comma-separated list of dimensions"
        ),
        filters: str = typer.Option(
            None, "--filters", "-f", help='JSON string with filters (e.g., \'{"region": "North"}\')'
        ),
        limit: int = typer.Option(None, "--limit", "-l", help="Maximum number of rows"),
        output: str = typer.Option(None, "--output", "-o", help="Output file path (JSON format)"),
    ) -> None:
        """Execute an OLAP-style query on a star schema."""
        try:
            console.print(f"\n[bold blue]Querying star schema:[/bold blue] {star_schema_name}\n")

            # Parse measures
            measures_list = [m.strip() for m in measures.split(",")]

            # Parse dimensions
            dimensions_list = []
            if dimensions:
                dimensions_list = [d.strip() for d in dimensions.split(",")]

            # Parse filters
            filters_dict = {}
            if filters:
                try:
                    filters_dict = json.loads(filters)
                except json.JSONDecodeError:
                    console.print(
                        f"[bold red]✗ Error:[/bold red] Invalid JSON in filters: {filters}\n"
                    )
                    sys.exit(1)

            result = generate_star_schema_query(
                star_schema_name=star_schema_name,
                measures=measures_list,
                dimensions=dimensions_list,
                filters=filters_dict,
                limit=limit,
            )

            if result["status"] == "error":
                console.print(f"[bold red]✗ Error:[/bold red] {result['message']}\n")
                sys.exit(1)

            if output:
                output_data = {
                    "star_schema_name": result.get("star_schema_name"),
                    "sql": result.get("sql"),
                    "status": result["status"],
                    "message": result["message"],
                }
                with open(output, "w") as f:
                    json.dump(output_data, f, indent=2)
                console.print(f"[green]✓ Query saved to:[/green] {output}\n")
            else:
                console.print(f"[bold green]✓ {result['message']}[/bold green]")
                if result.get("sql"):
                    console.print(f"\nSQL:\n{result['sql']}\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("delete")
    def delete_star_schema_cmd(
        star_schema_name: str = typer.Argument(..., help="Star schema name to delete"),
    ) -> None:
        """Delete a star schema."""
        try:
            console.print(f"\n[bold blue]Deleting star schema:[/bold blue] {star_schema_name}\n")

            result = delete_star_schema(star_schema_name)

            if result["status"] == "error":
                console.print(f"[bold red]✗ Error:[/bold red] {result['message']}\n")
                sys.exit(1)

            console.print(f"[bold green]✓ {result['message']}[/bold green]\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)
