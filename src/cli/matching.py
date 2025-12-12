"""Schema matching CLI commands."""

import json

import typer
from rich.console import Console
from rich.table import Table

from src.core.matching.matching import match_tables

console = Console()


def register_matching_commands(app: typer.Typer) -> None:
    """Register schema matching commands with the CLI app."""

    @app.command("match")
    def match_schemas(
        source_catalog: str = typer.Option(..., help="Source catalog name"),
        source_schema: str = typer.Option(..., help="Source schema name"),
        source_table: str = typer.Option(..., help="Source table name"),
        target_catalog: str = typer.Option(..., help="Target catalog name"),
        target_schema: str = typer.Option(..., help="Target schema name"),
        target_table: str = typer.Option(..., help="Target table name"),
        threshold: float = typer.Option(0.8, help="Confidence threshold (0.0-1.0)"),
        output: str = typer.Option(
            None,
            "--output",
            "-o",
            help="Output file path to save matches as JSON",
        ),
    ) -> None:
        """
        Match columns between two tables across different catalogs.

        Uses Levenshtein distance algorithm to automatically identify
        relationships between columns in different data sources.
        """
        try:
            console.print(
                f"\n[bold blue]Matching schemas:[/bold blue] "
                f"{source_catalog}.{source_schema}.{source_table} ↔ "
                f"{target_catalog}.{target_schema}.{target_table}\n",
            )

            result = match_tables(
                catalog_a=source_catalog,
                schema_a=source_schema,
                table_a=source_table,
                catalog_b=target_catalog,
                schema_b=target_schema,
                table_b=target_table,
                threshold=threshold,
            )

            # Display results
            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("Source Column", style="cyan")
            table.add_column("Target Column", style="green")
            table.add_column("Confidence", justify="right", style="yellow")

            for match in result["matches"]:
                table.add_row(
                    match["source_col"],
                    match["target_col"],
                    f"{match['confidence']:.3f}",
                )

            console.print(table)
            console.print(
                f"\n[bold green]✓ Found {result['match_count']} matches[/bold green] "
                f"(threshold: {result['threshold']})\n",
            )

            # Save to file if output path provided
            if output:
                with open(output, "w") as f:
                    json.dump(result["matches"], f, indent=2)
                console.print(f"[bold green]✓ Matches saved to:[/bold green] {output}\n")
        except Exception as exc:
            console.print(f"\n[bold red]✗ Error:[/bold red] {exc}\n")
            raise typer.Exit(1)
