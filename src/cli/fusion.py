"""Fusion view CLI commands."""

import json

import typer
from rich.console import Console

from src.core.fusion.fusion import generate_fusion_from_matches
from src.core.matching.matching import match_tables

console = Console()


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
