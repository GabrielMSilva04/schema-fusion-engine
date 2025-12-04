import typer

app = typer.Typer(help="SchemaFusion Configuration Manager CLI")


@app.command("check")
def check_environment() -> None:
    """
    Basic environment check placeholder.

    This will later validate connectivity to Trino, Postgres, Mongo, and Redis,
    and verify that SchemaFusion configuration is consistent.
    """
    typer.echo("SchemaFusion environment check: OK (skeleton)")


@app.command("version")
def version() -> None:
    """Print SchemaFusion middleware version."""
    typer.echo("SchemaFusion CLI version 0.1.0")


def main() -> None:
    app()


if __name__ == "__main__":
    main()


