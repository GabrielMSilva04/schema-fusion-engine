"""Schema matching CLI commands."""

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from src.core.matching.matching import batch_match_tables, clear_match_cache, match_tables

console = Console()


def _display_match_results(result: dict, output: str | None = None) -> None:
    """Display match results in a table format and optionally save to file.

    Args:
        result: Match result dictionary
        output: Optional output file path
    """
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

    if output:
        with open(output, "w") as f:
            json.dump(result["matches"], f, indent=2)
        console.print(f"[bold green]✓ Matches saved to:[/bold green] {output}\n")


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

            _display_match_results(result, output)
        except Exception as exc:
            console.print(f"\n[bold red]✗ Error:[/bold red] {exc}\n")
            raise typer.Exit(1)

    @app.command("batch")
    def batch_match_cmd(
        request_file: str = typer.Option(
            ..., "--file", "-f", help="Path to batch match request JSON file"
        ),
        output: str = typer.Option(None, "--output", "-o", help="Output file path (JSON format)"),
    ) -> None:
        """Batch match multiple source tables against multiple target tables."""
        try:
            console.print(f"\n[bold blue]Batch matching from:[/bold blue] {request_file}\n")

            with open(request_file) as f:
                request_data = json.load(f)

            source_tables = request_data.get("source_tables", [])
            target_tables = request_data.get("target_tables", [])
            threshold = request_data.get("threshold", 0.8)
            type_aware = request_data.get("type_aware", True)
            auto_detect_join_keys = request_data.get("auto_detect_join_keys", True)
            instance_based = request_data.get("instance_based", False)
            instance_sample_size = request_data.get("instance_sample_size", 1000)

            console.print(
                f"Matching {len(source_tables)} source(s) × {len(target_tables)} target(s)\n"
            )

            results = batch_match_tables(
                source_tables=source_tables,
                target_tables=target_tables,
                threshold=threshold,
                type_aware=type_aware,
                auto_detect_join_keys=auto_detect_join_keys,
                instance_based=instance_based,
                instance_sample_size=instance_sample_size,
            )

            total_matches = sum(r.get("match_count", 0) for r in results)
            successful_matches = len([r for r in results if r.get("match_count", 0) > 0])

            output_data = {
                "results": results,
                "total_matches": total_matches,
                "successful_matches": successful_matches,
                "failed_matches": len(source_tables) * len(target_tables) - len(results),
            }

            if output:
                with open(output, "w") as f:
                    json.dump(output_data, f, indent=2)
                console.print(f"[green]✓ Results saved to:[/green] {output}\n")
            else:
                # Display summary
                console.print("[bold green]✓ Batch matching completed[/bold green]")
                console.print(f"Total matches: {total_matches}")
                console.print(f"Successful pairs: {successful_matches}/{len(results)}")
                console.print()

        except FileNotFoundError:
            console.print(f"[bold red]✗ Error:[/bold red] File not found: {request_file}\n")
            sys.exit(1)
        except json.JSONDecodeError as exc:
            console.print(f"[bold red]✗ Error:[/bold red] Invalid JSON: {exc}\n")
            sys.exit(1)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)

    @app.command("cache")
    def clear_match_cache_cmd() -> None:
        """Clear the schema matching cache."""
        try:
            console.print("\n[bold blue]Clearing match cache...[/bold blue]\n")

            clear_match_cache()

            console.print("[bold green]✓ Match cache cleared[/bold green]\n")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}\n")
            sys.exit(1)
