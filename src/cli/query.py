"""Query execution CLI commands."""

import json
import sys

import typer
from rich.console import Console
from rich.table import Table

from src.core.query.query_executor import query_executor

console = Console()


def register_query_commands(app: typer.Typer) -> None:
    """Register query execution commands with the CLI app."""

    @app.command("execute")
    def execute_query(
        query: str = typer.Argument(..., help="SQL query to execute"),
        catalog: str = typer.Option(None, "--catalog", "-c", help="Catalog name"),
        schema: str = typer.Option(None, "--schema", "-s", help="Schema name"),
        max_rows: int = typer.Option(1000, "--max-rows", "-m", help="Maximum rows to return"),
        output: str = typer.Option(None, "--output", "-o", help="Output file path (JSON format)"),
        format: str = typer.Option(
            "table", "--format", "-f", help="Output format: table, json, csv"
        ),
    ) -> None:
        """
        Execute a SQL query through Trino.

        Executes a SQL query that can span multiple catalogs and data sources,
        enabling data federation and virtualization.

        Examples:
            schemafusion query execute "SELECT * FROM postgres.public.users LIMIT 10"
            schemafusion query execute "SELECT * FROM users" --catalog postgres --schema public
            schemafusion query execute "SELECT * FROM users" --output results.json --format json
        """
        try:
            console.print(f"\n[bold blue]Executing query:[/bold blue] {query[:100]}...\n")

            # Execute query
            result = query_executor.execute(
                query=query,
                catalog=catalog,
                schema=schema,
                max_rows=max_rows,
            )

            # Handle errors
            if result.error:
                console.print(f"[bold red]✗ Query failed:[/bold red] {result.error}\n")
                if result.execution_time_ms:
                    console.print(f"Execution time: {result.execution_time_ms}ms\n")
                sys.exit(1)

            # Display results
            if format == "json":
                output_data = {
                    "query": result.query,
                    "columns": result.columns,
                    "rows": result.rows,
                    "row_count": result.row_count,
                    "execution_time_ms": result.execution_time_ms,
                    "cached": result.cached,
                }
                output_str = json.dumps(output_data, indent=2)
                if output:
                    with open(output, "w") as f:
                        f.write(output_str)
                    console.print(f"[green]✓ Results saved to:[/green] {output}\n")
                else:
                    console.print(output_str)
            elif format == "csv":
                if not result.columns or not result.rows:
                    console.print("[yellow]No data to display[/yellow]\n")
                    sys.exit(0)

                # CSV header
                csv_lines = [",".join(result.columns)]
                # CSV rows
                for row in result.rows:
                    csv_lines.append(",".join(str(val) for val in row))

                csv_output = "\n".join(csv_lines)
                if output:
                    with open(output, "w") as f:
                        f.write(csv_output)
                    console.print(f"[green]✓ Results saved to:[/green] {output}\n")
                else:
                    console.print(csv_output)
            else:  # table format (default)
                if not result.columns or not result.rows:
                    console.print("[yellow]No data returned[/yellow]\n")
                    if result.execution_time_ms:
                        console.print(f"Execution time: {result.execution_time_ms}ms\n")
                    sys.exit(0)

                # Create table
                table = Table(show_header=True, header_style="bold magenta")
                for col in result.columns:
                    table.add_column(col, style="cyan")

                # Add rows (limit display to avoid overwhelming terminal)
                display_rows = result.rows[:100]  # Show first 100 rows
                for row in display_rows:
                    table.add_row(*[str(val) for val in row])

                console.print(table)

                if len(result.rows) > 100:
                    console.print(
                        f"\n[yellow]Showing first 100 of {len(result.rows)} rows[/yellow]"
                    )

            # Summary
            cache_indicator = " (cached)" if result.cached else ""
            console.print(
                f"\n[bold green]✓ Query executed successfully[/bold green]{cache_indicator}"
            )
            console.print(f"Rows returned: {result.row_count}")
            if result.execution_time_ms:
                console.print(f"Execution time: {result.execution_time_ms}ms")
            console.print()

        except Exception as exc:
            console.print(f"\n[bold red]✗ Error:[/bold red] {exc}\n")
            sys.exit(1)
